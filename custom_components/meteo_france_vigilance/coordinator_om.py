"""Récupération et mise en forme de la vigilance outre-mer.

Un coordinateur distinct de celui de la métropole, et c'est délibéré : les
deux services n'ont ni la même adresse, ni la même clé, ni la même forme de
réponse. Séparés, une panne outre-mer laisse les départements métropolitains
à jour, et réciproquement.

Ce que produit ce fichier est en revanche identique à ce que produit la
métropole : les mêmes dictionnaires, les mêmes clés, les mêmes couleurs
normalisées. Les capteurs et la carte ne savent pas d'où vient ce qu'ils
affichent, et n'ont pas à le savoir.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import VigilanceApiError
from .api_om import VigilanceOmApi
from .const import (
    BASINS,
    CONF_BASINS,
    CONF_SCAN_INTERVAL,
    CYCLONE_PHASES,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    KEEP_WITHOUT_VALIDITY,
    UNKNOWN_PHENOMENON,
    basin_has_cyclone,
    basin_scale,
    scale_color,
    scale_phenomenon,
)
from .coordinator import FailureRetryMixin, PeriodInfo, VigilanceData

_LOGGER = logging.getLogger(__name__)

# Le service ne distingue pas aujourd'hui et demain comme le fait la
# métropole : il publie une chronologie continue. Tout est donc rangé sous
# « aujourd'hui », et « demain » reste vide plutôt que d'inventer un découpage.
OM_PERIOD = "today"


class VigilanceOmCoordinator(FailureRetryMixin, DataUpdateCoordinator[VigilanceData]):
    """Interroge la vigilance outre-mer et distribue le résultat."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Construire le coordinateur à partir de l'entrée de configuration."""
        options = {**entry.data, **entry.options}
        self.entry = entry
        self.basins: list[str] = list(options.get(CONF_BASINS, []))
        self.api = VigilanceOmApi(async_get_clientsession(hass))
        # Les libellés publiés par le service, par bassin. Chargés une fois et
        # gardés : ils ne changent pas d'un quart d'heure à l'autre, et le
        # composant doit tenir sans eux.
        self._labels: dict[str, dict[int, str]] = {}
        # Les nouveautés déjà signalées, pour ne les dire qu'une fois.
        self._reported: set[str] = set()
        # Par bassin : le dernier bulletin reçu et quand, puis depuis quand le
        # service ne répond plus pour lui. Voir _kept.
        self._last: dict[str, tuple[dict[str, dict[str, Any]], datetime]] = {}
        self._unreachable_since: dict[str, datetime] = {}

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_om",
            update_interval=timedelta(
                minutes=int(options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
            ),
        )

    async def _async_update_data(self) -> VigilanceData:
        """Un cycle : un appel par bassin suivi, menés de front."""
        if not self.basins:
            return VigilanceData()

        results = await asyncio.gather(
            *(self._async_basin(code) for code in self.basins),
            return_exceptions=True,
        )

        data = VigilanceData()
        failures: list[str] = []
        now = dt_util.utcnow()
        for code, result in zip(self.basins, results):
            if isinstance(result, Exception):
                kept = self._kept(code, now)
                if kept is None:
                    failures.append(f"{code} : {result}")
                    continue
                if code not in self._unreachable_since:
                    self._unreachable_since[code] = now
                    _LOGGER.warning(
                        "Vigilance outre-mer injoignable pour %s, le dernier "
                        "bulletin reçu reste affiché tant qu'il est valide : %s",
                        code,
                        result,
                    )
                data.departments[code] = kept
                data.unreachable_since[code] = self._unreachable_since[code]
                continue
            if since := self._unreachable_since.pop(code, None):
                _LOGGER.info(
                    "Vigilance outre-mer de nouveau joignable pour %s "
                    "(injoignable depuis %s)",
                    code,
                    dt_util.as_local(since).strftime("%d/%m %H:%M"),
                )
            self._last[code] = (result, now)
            data.departments[code] = result

        # Un territoire en échec suffit à réessayer vite : c'est lui qui
        # affiche un bulletin figé, ou plus rien.
        if any(isinstance(result, Exception) for result in results):
            self._schedule_failure_retry()
        else:
            self._cancel_failure_retry()

        # Tous les bassins en échec : c'est le service qui ne répond pas, et
        # les entités doivent le dire. Un seul en échec laisse les autres à
        # jour — la panne d'un bassin n'est pas celle des autres.
        if failures and len(failures) == len(self.basins):
            raise UpdateFailed(" ; ".join(failures))
        for failure in failures:
            _LOGGER.warning("Vigilance outre-mer indisponible — %s", failure)

        data.periods[OM_PERIOD] = PeriodInfo(echeance="J")
        return data

    async def async_shutdown(self) -> None:
        """Annuler le nouvel essai en attente avec le coordinateur."""
        self._cancel_failure_retry()
        await super().async_shutdown()

    def _kept(self, code: str, now: datetime) -> dict[str, dict[str, Any]] | None:
        """Le dernier bulletin reçu pour un bassin, s'il vaut encore.

        Comme en métropole : une coupure du service ne doit pas vider la carte
        tant que le dernier bulletin reçu court encore. Sa fin de validité le
        dit ; sans elle, il est gardé un temps borné après sa réception.
        """
        last = self._last.get(code)
        if last is None:
            return None
        result, received = last
        end = result.get(OM_PERIOD, {}).get("end_time")
        if end is not None:
            return result if end > now else None
        return result if now - received < KEEP_WITHOUT_VALIDITY else None

    async def _async_basin(self, code: str) -> dict[str, dict[str, Any]]:
        """La vigilance d'un bassin, sous la forme que lisent les capteurs."""
        payload = await self.api.async_get_bulletin(code)
        await self._async_labels(code)
        return self._parse(code, payload)

    async def _async_labels(self, code: str) -> None:
        """Charger les libellés d'un bassin, sans jamais en dépendre."""
        if code in self._labels:
            return
        try:
            dictionary = await self.api.async_get_dictionary(code)
        except VigilanceApiError as err:
            # Les tables du composant suffisent à nommer : on note et on
            # continue, plutôt que de faire échouer un cycle pour des libellés.
            _LOGGER.debug("Libellés indisponibles pour %s : %s", code, err)
            self._labels[code] = {}
            return
        self._labels[code] = {
            int(item["id"]): str(item["name"])
            for item in dictionary.get("phenomenons", [])
            if item.get("id") is not None and item.get("name")
        }

    # ── Lecture ───────────────────────────────────────────────────────────────

    def _parse(self, code: str, payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """Transformer la réponse d'un bassin en données d'entités."""
        scale = basin_scale(code)
        colour = scale_color(scale, _as_int(payload.get("color_max")))
        updated = _moment(payload.get("update_time"))
        end = _moment(payload.get("end_validity_time"))

        timelines = {
            _as_int(item.get("phenomenon_id")): item.get("timelaps_items") or []
            for item in payload.get("timelaps") or []
        }

        phenomena = [
            self._phenomenon(code, scale, item, timelines)
            for item in payload.get("phenomenons_items") or []
        ]
        # Le plus grave en tête, comme en métropole : l'ordre du service varie.
        phenomena.sort(key=_severity)
        self._check_novelties(code, phenomena)

        return {
            OM_PERIOD: {
                # `department` reste le nom de la clé : c'est ce que lisent la
                # carte et les modèles écrits avant l'outre-mer. `domain` et
                # `basin` s'ajoutent à côté pour ce qui est propre aux bassins.
                "department": code,
                "department_name": BASINS.get(code, {}).get("name", code),
                "domain": code,
                "basin": code,
                "scale": scale,
                "period": OM_PERIOD,
                "echeance": "J",
                "available": True,
                # La chronologie est continue : rien n'y est périmé au sens du
                # bulletin métropolitain, qui vaut pour une journée donnée.
                "expired": False,
                "color": (colour or {}).get("color"),
                "color_name": (colour or {}).get("color_name"),
                "color_id": _as_int(payload.get("color_max")),
                "color_hex": (colour or {}).get("color_hex"),
                "color_native": (colour or {}).get("native"),
                "begin_time": updated,
                "end_time": end,
                "comment": _comment(payload.get("text")),
                "phenomena": phenomena,
                "alerts": [p for p in phenomena if p["color"] in ("orange", "red")],
                "cyclone_phase": self._cyclone_phase(code, scale, phenomena),
            }
        }

    def _phenomenon(
        self,
        code: str,
        scale: str,
        item: dict[str, Any],
        timelines: dict[int | None, list[dict[str, Any]]],
    ) -> dict[str, Any]:
        """Un phénomène du bassin, dit avec le vocabulaire de la métropole."""
        phenomenon_id = _as_int(item.get("phenomenon_id")) or 0
        meta = scale_phenomenon(scale, phenomenon_id)
        raw_color = _as_int(item.get("phenomenon_max_color_id"))
        colour = scale_color(scale, raw_color)

        slots = []
        for slot in timelines.get(phenomenon_id, []):
            slot_colour = scale_color(scale, _as_int(slot.get("color_id"))) or {}
            slots.append(
                {
                    "begin_time": _moment(slot.get("begin_time")),
                    "end_time": _moment(slot.get("end_time")),
                    "color_id": _as_int(slot.get("color_id")),
                    "color": slot_colour.get("color"),
                    "color_hex": slot_colour.get("color_hex"),
                }
            )

        # Les créneaux du niveau le plus grave, pour dire « à quelle heure ».
        matching = [s for s in slots if s["color_id"] == raw_color]
        begins = [s["begin_time"] for s in matching if s["begin_time"]]
        ends = [s["end_time"] for s in matching if s["end_time"]]

        return {
            "phenomenon_id": phenomenon_id,
            "phenomenon_max_color_id": raw_color,
            # Le libellé du service quand on l'a — outre-mer, « Fortes pluies
            # et orages » recouvre ce que la métropole sépare en pluie et
            # orages. À défaut, celui du composant, qui reste juste.
            "phenomenon": self._labels.get(code, {}).get(phenomenon_id, meta["name"]),
            "slug": meta["slug"],
            "icon": meta["icon"],
            "color_id": raw_color,
            "color": (colour or {}).get("color"),
            "color_name": (colour or {}).get("color_name"),
            "color_hex": (colour or {}).get("color_hex"),
            "color_native": (colour or {}).get("native"),
            "begin_time": min(begins) if begins else None,
            "end_time": max(ends) if ends else None,
            "timeline": slots,
        }

    def _check_novelties(self, code: str, phenomena: list[dict[str, Any]]) -> None:
        """Dire, une fois, un phénomène ou un niveau que les tables ignorent.

        Comme en métropole : le capteur passe à « inconnu » sans rien casser,
        et le journal dit pourquoi — le « sépia » calédonien, par exemple, que
        rien ne documente encore.
        """
        for p in phenomena:
            if p["slug"] == UNKNOWN_PHENOMENON["slug"]:
                self._warn_once(
                    f"{code}:phenomenon:{p['phenomenon_id']}",
                    "%s : phénomène %s inconnu de ce composant — affiché « %s ». "
                    "Signalez-le sur le dépôt",
                    code,
                    p["phenomenon_id"],
                    p["phenomenon"],
                )
            if p["color_id"] is not None and p["color"] is None:
                self._warn_once(
                    f"{code}:color:{p['color_id']}",
                    "%s : niveau de couleur %s inconnu de ce composant "
                    "(phénomène %s), affiché sans couleur. Signalez-le sur le "
                    "dépôt",
                    code,
                    p["color_id"],
                    p["phenomenon_id"],
                )

    def _warn_once(self, key: str, message: str, *args: Any) -> None:
        """Avertir une seule fois par nouveauté et par session."""
        if key in self._reported:
            return
        self._reported.add(key)
        _LOGGER.warning(message, *args)

    @staticmethod
    def _cyclone_phase(
        code: str, scale: str, phenomena: list[dict[str, Any]]
    ) -> str | None:
        """La phase cyclonique du bassin, si le bassin en connaît une.

        Distincte de l'intensité : une vigilance orange pour fortes pluies
        n'est pas une alerte orange cyclonique. C'est ce que publiera un
        capteur à part.
        """
        if not basin_has_cyclone(code):
            return None
        phases = CYCLONE_PHASES.get(scale, {})
        cyclone = next((p for p in phenomena if p["slug"] == "cyclone"), None)
        if not cyclone:
            return "none"
        return phases.get(cyclone["color_id"], "none")


# La gravité d'un phénomène, pour le tri. Pas son numéro de couleur : outre-mer
# il ne dit pas la gravité — le bleu-gris de la Réunion (6, phase de
# sauvegarde) passerait devant un rouge (4), le « sépia » calédonien (99),
# dont on ignore le sens, devant tout. On trie donc par couleur normalisée, un
# niveau inconnu en dernier.
_COLOR_RANK: dict[str | None, int] = {"red": 4, "orange": 3, "yellow": 2, "green": 1}
# À couleur égale, le violet « confinez-vous » passe devant un rouge
# ordinaire, et la phase de sauvegarde (gris, bleu-gris) après un jaune.
_NATIVE_RANK: dict[str | None, int] = {"purple": 1, "grey": -1, "blue_grey": -1}


def _severity(item: dict[str, Any]) -> tuple[int, int, int, int]:
    """Clé de tri : du plus grave au moins grave, puis par phénomène.

    À couleur et nuance égales, le numéro brut départage : à la Réunion, le
    rouge cyclonique (9) passe devant le rouge ordinaire (4).
    """
    return (
        -_COLOR_RANK.get(item["color"], 0),
        -_NATIVE_RANK.get(item["color_native"], 0),
        -(item["color_id"] or 0),
        item["phenomenon_id"],
    )


def _moment(value: Any) -> datetime | None:
    """Un horodatage du service, qui les compte en secondes depuis 1970.

    Rendu conscient de son fuseau : la métropole publie des dates ISO déjà
    situées, et comparer les deux sans cela lèverait une erreur.
    """
    try:
        return datetime.fromtimestamp(int(value), tz=UTC)
    except (TypeError, ValueError, OSError):
        return None


def _comment(text: Any) -> str | None:
    """Le commentaire du bassin, dont la forme varie d'un service à l'autre.

    Chaque bassin range son texte à sa façon : des blocs `title` + `text`
    (Mayotte), des lignes `text_items` (Antilles, Saint-Pierre-et-Miquelon),
    des blocs `bloc_title` qui contiennent eux-mêmes des blocs (Polynésie).
    On garde les titres, sans lesquels « Jeudi en matinée » ne dit pas que
    c'est le début de l'événement.
    """
    if not text:
        return None
    if isinstance(text, str):
        return text.strip() or None
    if isinstance(text, dict):
        joined = " ".join(_lines(text.get("text_bloc_item")))
        return joined or None
    return None


def _lines(node: Any) -> list[str]:
    """Les lignes d'un fragment de texte, titres compris, dans l'ordre."""
    if isinstance(node, str):
        line = " ".join(node.split())
        return [line] if line else []
    if isinstance(node, list):
        return [line for item in node for line in _lines(item)]
    if isinstance(node, dict):
        body = _lines(node.get("text")) + _lines(node.get("text_items"))
        title = _lines(node.get("bloc_title") or node.get("title"))
        if title and body:
            return [f"{title[0]} : {body[0]}", *body[1:]]
        return title or body
    return []


def _as_int(value: Any) -> int | None:
    """Entier tolérant : le service mélange « 3 » et 3 selon les champs."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
