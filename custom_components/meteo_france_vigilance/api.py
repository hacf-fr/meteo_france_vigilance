"""Accès à l'API DPVigilance de Météo France.

Deux ressources seulement : le bulletin JSON (`cartevigilance/encours`) et les
deux vignettes nationales PNG. Le reste du fichier existe parce que cette API
répond mal de temps en temps — un 502 ou un corps vide, quelques secondes après
une bascule de bulletin — et qu'une mise à jour ratée éteindrait les entités
alors qu'un simple nouvel essai suffit.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
from dataclasses import dataclass
from datetime import UTC, datetime
import json
import logging
from typing import Any

import aiohttp
from aiohttp import ClientError, ClientResponseError, ClientSession

from .const import (
    API_BULLETIN,
    API_MAP,
    API_RETRIES,
    API_RETRY_DELAY,
    API_TIMEOUT,
    MAP_MIN_BYTES,
)

_LOGGER = logging.getLogger(__name__)


class VigilanceApiError(Exception):
    """L'API n'a pas répondu correctement."""


class VigilanceAuthError(VigilanceApiError):
    """Clé d'API refusée : ni un nouvel essai ni une attente n'y changeront rien."""

    def __init__(self, message: str, key_info: ApiKeyInfo | None = None) -> None:
        """Garder, avec le message, ce que la clé dit d'elle-même."""
        super().__init__(message)
        self.key_info = key_info if key_info is not None else ApiKeyInfo()


# Les codes de la passerelle Météo France (un WSO2 API Manager), traduits pour
# qui lit le journal : « HTTP 401 » seul ne dit pas si la clé manque, est
# fausse ou n'ouvre pas cette API, et « HTTP 500 » ne dit pas que c'est le
# serveur de Météo France qui est en pause.
GATEWAY_HINTS: dict[str, str] = {
    # Authentification (401)
    "900900": "échec d'authentification non précisé",
    "900901": "clé invalide, expirée ou incomplète",
    "900902": "clé absente de la requête",
    "900903": "jeton expiré — un token OAuth2 ne vit qu'une heure, il faut une API Key",
    "900904": "jeton désactivé ou révoqué",
    "900905": "type de jeton refusé — il faut une API Key",
    # Autorisation (403)
    "900906": "ressource inconnue de l'API",
    "900907": "API temporairement bloquée par Météo France",
    "900908": "application non abonnée à l'API Vigilance",
    "900909": "abonnement à l'API Vigilance inactif",
    "900910": "la clé n'ouvre pas cette ressource",
    # Serveur Météo France injoignable derrière la passerelle (5xx)
    "101503": "connexion au serveur Météo France impossible",
    "101504": "serveur Météo France trop lent à répondre",
    "101505": "connexion fermée par le serveur Météo France",
    "101508": "connexion au serveur Météo France trop longue à établir",
    "303000": "serveur Vigilance suspendu par la passerelle Météo France",
    "303001": "serveur Vigilance suspendu par la passerelle Météo France",
    "303002": "serveur Vigilance suspendu par la passerelle Météo France",
}
# 900800 à 900807 : les différents plafonds de requêtes.
GATEWAY_HINT_THROTTLED: str = "quota de requêtes dépassé"

# Le corps d'erreur est un petit JSON ; au-delà, ce n'est pas lui.
ERROR_BODY_MAX: int = 4096
ERROR_DESCRIPTION_MAX: int = 200


async def _describe_error(response: aiohttp.ClientResponse) -> str:
    """« HTTP 500, 303001 Runtime Error (…) — description » pour le journal.

    La passerelle renvoie `{"code", "message", "description"}` ; c'est là que
    se trouve la vraie cause. Un corps illisible (page HTML d'un 502, corps
    vide) laisse seulement le statut : décrire l'erreur ne doit jamais en
    lever une autre.
    """
    text = f"HTTP {response.status}"
    try:
        raw = await response.content.read(ERROR_BODY_MAX)
        body = json.loads(raw)
    except Exception:  # noqa: BLE001 — corps non JSON, tronqué, connexion close
        return text
    if not isinstance(body, dict) or "code" not in body:
        return text

    code = str(body.get("code"))
    text += f", {code}"
    if message := str(body.get("message") or "").strip():
        text += f" {message}"
    hint = GATEWAY_HINTS.get(code) or (
        GATEWAY_HINT_THROTTLED if code.startswith("9008") else None
    )
    if hint:
        text += f" ({hint})"
    description = str(body.get("description") or "").strip()
    # Les descriptions des 9009xx répètent le message ; les autres apprennent
    # quelque chose (« State : SUSPENDED », l'heure de fin d'un quota).
    if description and not code.startswith("9009"):
        if len(description) > ERROR_DESCRIPTION_MAX:
            description = description[:ERROR_DESCRIPTION_MAX] + "…"
        text += f" — {description}"
    return text


# ── La clé elle-même ──────────────────────────────────────────────────────────
#
# Une API Key du portail est un JWT signé : en-tête, contenu, signature, séparés
# par des points. Le contenu est lisible sans secret : type de jeton, date
# d'expiration, API souscrites. De quoi dire *pourquoi* Météo France refuse une
# clé — l'API reste seule juge : rien ici ne bloque une clé qu'elle accepte.

# Le contexte de l'API Vigilance dans `subscribedAPIs`.
VIGILANCE_CONTEXT: str = "/public/DPVigilance/"
# Une signature RS256 fait 256 octets, soit 342 caractères en base64url ; plus
# courte, la clé a été coupée au copier-coller.
RSA_SIGNATURE_MIN_CHARS: int = 342

KEY_TRUNCATED = "truncated"
KEY_NOT_API_KEY = "not_api_key"
KEY_EXPIRED = "expired"
KEY_NOT_SUBSCRIBED = "not_subscribed"


@dataclass(frozen=True, slots=True)
class ApiKeyInfo:
    """Ce que la clé dit d'elle-même. `problem` : l'une des KEY_* ou None."""

    problem: str | None = None
    expires: datetime | None = None

    def describe(self) -> str | None:
        """La cause probable d'un refus, pour le journal."""
        if self.problem == KEY_TRUNCATED:
            return "la clé semble incomplète, copiez-la en entier depuis le portail"
        if self.problem == KEY_NOT_API_KEY:
            return (
                "c'est un token OAuth2 (« Generate Token »), valable une heure, "
                "et non une API Key"
            )
        if self.problem == KEY_EXPIRED and self.expires:
            return f"la clé a expiré le {self.expires:%d/%m/%Y}"
        if self.problem == KEY_NOT_SUBSCRIBED:
            return "la clé n'est pas abonnée à l'API « DonneesPubliquesVigilance »"
        return None


def _b64url_json(segment: str) -> Any:
    """Décoder un segment de JWT ; ValueError si ce n'en est pas un."""
    try:
        raw = base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))
    except (binascii.Error, ValueError) as err:
        raise ValueError(str(err)) from err
    return json.loads(raw)


def clean_api_key(api_key: str) -> str:
    """La clé nue : le portail la délivre parfois préfixée de « Bearer »."""
    return api_key.strip().removeprefix("Bearer ").strip()


def inspect_api_key(api_key: str, now: datetime | None = None) -> ApiKeyInfo:
    """Lire la clé sans la vérifier : forme, type, expiration, abonnement."""
    parts = clean_api_key(api_key).split(".")
    if len(parts) != 3 or not all(parts):
        return ApiKeyInfo(KEY_TRUNCATED)
    try:
        header = _b64url_json(parts[0])
        claims = _b64url_json(parts[1])
    except ValueError:
        return ApiKeyInfo(KEY_TRUNCATED)
    if not isinstance(header, dict) or not isinstance(claims, dict):
        return ApiKeyInfo(KEY_TRUNCATED)

    expires: datetime | None = None
    if isinstance(claims.get("exp"), (int, float)):
        try:
            expires = datetime.fromtimestamp(claims["exp"], UTC)
        except (OverflowError, OSError, ValueError):
            expires = None

    if (
        str(header.get("alg", "")).startswith(("RS", "PS"))
        and len(parts[2]) < RSA_SIGNATURE_MIN_CHARS
    ):
        return ApiKeyInfo(KEY_TRUNCATED, expires)
    if claims.get("token_type") != "apiKey":
        return ApiKeyInfo(KEY_NOT_API_KEY, expires)
    if expires and expires <= (now or datetime.now(UTC)):
        return ApiKeyInfo(KEY_EXPIRED, expires)
    subscribed = claims.get("subscribedAPIs")
    if isinstance(subscribed, list) and not any(
        isinstance(api, dict)
        and str(api.get("context", "")).startswith(VIGILANCE_CONTEXT)
        for api in subscribed
    ):
        return ApiKeyInfo(KEY_NOT_SUBSCRIBED, expires)
    return ApiKeyInfo(None, expires)


class VigilanceApi:
    """Client de l'API, sans état — la session est celle de Home Assistant."""

    def __init__(
        self, session: ClientSession, api_key: str, retries: int = API_RETRIES
    ) -> None:
        """Retenir la session partagée et la clé d'application.

        `retries` : le coordinateur garde l'échelle complète — un cycle raté se
        rattrape au suivant. Le flux de configuration, lui, passe 1 : mieux
        vaut répondre « connexion impossible » en trente secondes que bloquer
        le formulaire deux minutes, resoummettre relançant l'essai.
        """
        self._session = session
        self._retries = max(1, retries)
        # Le portail délivre parfois la clé préfixée ; l'en-tête `apikey`
        # attend la valeur nue, et un préfixe collé donne un 401 illisible.
        self._api_key = clean_api_key(api_key)

    def key_info(self) -> ApiKeyInfo:
        """Ce que la clé dit d'elle-même (expiration, type, abonnement)."""
        return inspect_api_key(self._api_key)

    @property
    def _headers(self) -> dict[str, str]:
        return {"accept": "*/*", "apikey": self._api_key}

    async def _async_get(self, url: str, *, binary: bool) -> Any:
        """Un GET, retenté tant que l'échec peut être passager.

        Renvoie le JSON décodé ou les octets bruts. Les 401/403 sortent tout de
        suite : c'est la clé qui est en cause, et Home Assistant doit demander à
        l'utilisateur d'en saisir une autre plutôt que de boucler.
        """
        last_error: Exception | None = None

        for attempt in range(1, self._retries + 1):
            try:
                async with self._session.get(
                    url,
                    headers=self._headers,
                    timeout=aiohttp.ClientTimeout(total=API_TIMEOUT),
                ) as response:
                    if response.status in (401, 403):
                        # Le code de la passerelle dit ce qu'elle refuse ; la
                        # clé, lue de près, dit souvent pourquoi.
                        info = self.key_info()
                        message = (
                            "Clé d'API refusée par Météo France : "
                            f"{await _describe_error(response)}"
                        )
                        if cause := info.describe():
                            message += f" ; {cause}"
                        raise VigilanceAuthError(message, info)
                    if response.status >= 400:
                        # Pas `raise_for_status()` : son message s'arrête au
                        # statut, et le code de la passerelle est perdu.
                        raise VigilanceApiError(await _describe_error(response))

                    if not binary:
                        # Décodé à la main plutôt que par `response.json()` :
                        # d'une part l'API bascule en `text/plain` sur
                        # certaines erreurs applicatives et le type ne prouve
                        # rien ; d'autre part le bulletin France entière
                        # dépasse le mégaoctet, et le parser dans l'executor
                        # évite de bloquer la boucle d'événements à chaque
                        # cycle.
                        raw = await response.read()
                        payload = await asyncio.get_running_loop().run_in_executor(
                            None, json.loads, raw
                        )
                        if not isinstance(payload, dict) or "product" not in payload:
                            raise VigilanceApiError(
                                "Bulletin inattendu : clé « product » absente"
                            )
                        return payload

                    content = await response.read()
                    if len(content) < MAP_MIN_BYTES:
                        raise VigilanceApiError(
                            f"Vignette tronquée ({len(content)} octets)"
                        )
                    return content

            except VigilanceAuthError:
                raise
            except (ClientResponseError, ClientError, TimeoutError, ValueError) as err:
                last_error = err
                if attempt < self._retries:
                    _LOGGER.debug(
                        "%s : essai %s/%s échoué (%s), nouvelle tentative",
                        url,
                        attempt,
                        self._retries,
                        err,
                    )
                    # Attente croissante : une bascule de bulletin met quelques
                    # secondes à se propager côté Météo France.
                    await asyncio.sleep(API_RETRY_DELAY * attempt)
            except VigilanceApiError as err:
                last_error = err
                if attempt < self._retries:
                    await asyncio.sleep(API_RETRY_DELAY * attempt)

        raise VigilanceApiError(f"{url} : {last_error}") from last_error

    async def async_get_bulletin(self) -> dict[str, Any]:
        """Le bulletin de vigilance en cours, France entière."""
        return await self._async_get(API_BULLETIN, binary=False)

    async def async_get_map(self, period: str) -> bytes:
        """La vignette nationale d'une période (« today » ou « tomorrow »)."""
        return await self._async_get(API_MAP[period], binary=True)
