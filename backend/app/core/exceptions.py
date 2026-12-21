# =============================================================================
# Fichier: exceptions.py
# Projet: Rivesli - Application de révision en français
# Description: Définition des exceptions personnalisées de l'application,
#              mappées vers des réponses HTTP adaptées.
# =============================================================================
class DomainError(Exception):
    """Base class for business errors. Raised by services, mapped to HTTP in main.py."""

    code: str | None = None
    status_code: int = 400


class NotFoundError(DomainError):
    status_code = 404

    def __init__(self, what: str = "Ressource"):
        super().__init__(f"{what} introuvable")


class BadRequestError(DomainError):
    pass


class InvalidPdfError(BadRequestError):
    code = "pdf_invalide"

    def __init__(self):
        super().__init__("Ce fichier PDF est invalide ou illisible.")


class ScannedPdfError(BadRequestError):
    code = "pdf_scanne"

    def __init__(self):
        super().__init__(
            "Ce PDF semble être scanné : aucun texte n'a pu être extrait. "
            "Importe un PDF avec du texte sélectionnable."
        )


class PdfTooLongError(BadRequestError):
    code = "pdf_trop_long"

    def __init__(self, detail: str = "Ce PDF est trop long pour être résumé en une fiche."):
        super().__init__(detail)


class AiUnavailableError(DomainError):
    code = "service_ia_indisponible"
    status_code = 503

    def __init__(self):
        super().__init__("Le service de génération est momentanément indisponible. Réessaie dans quelques instants.")


class InvalidAiResponseError(DomainError):
    code = "reponse_invalide"
    status_code = 502

    def __init__(self):
        super().__init__("La réponse du service de génération était invalide. Réessaie.")


class AuthError(DomainError):
    code = "authentification_requise"
    status_code = 401

    def __init__(self, message: str = "Session invalide ou expirée."):
        super().__init__(message)


class InvalidCredentialsError(AuthError):
    code = "identifiants_invalides"

    def __init__(self):
        super().__init__("Email ou mot de passe incorrect.")


class AccountUnavailableError(BadRequestError):
    code = "compte_indisponible"

    def __init__(self):
        super().__init__("Impossible de créer ce compte. Vérifie tes informations.")


class QuotaExceededError(DomainError):
    code = "quota_depasse"
    status_code = 429

    def __init__(self, limit: int, is_guest: bool):
        message = (
            f"Tu as atteint la limite de {limit} générations aujourd'hui. "
            "Crée un compte pour continuer."
            if is_guest
            else f"Tu as atteint la limite de {limit} générations aujourd'hui. Réessaie demain."
        )
        super().__init__(message)
