# =============================================================================
# Fichier: summary.js
# Projet: Rivesli - Application de révision en français
# Description: Utilitaires de formatage pour les fiches résumé (statuts, messages d'erreur).
# =============================================================================
export const STATUS_LABELS = {
  en_cours: 'En cours',
  pret: 'Prêt',
  echec: 'Échec',
}

const ERROR_MESSAGES = {
  pdf_invalide: 'Ce PDF est invalide ou illisible.',
  pdf_scanne: 'PDF scanné : aucun texte n’est extractible. Importe un PDF avec du texte sélectionnable.',
  pdf_trop_long: 'PDF trop long : réduis le document ou importe un extrait plus court.',
  service_ia_indisponible: 'Service IA indisponible : réessaie dans quelques instants.',
  reponse_invalide: 'Réponse invalide du service IA : réessaie.',
}

export function statusLabel(status) {
  return STATUS_LABELS[status] || status || 'Inconnu'
}

export function statusTone(status) {
  return { en_cours: 'warning', pret: 'success', echec: 'danger' }[status] || 'neutral'
}

export function summaryErrorMessage(item) {
  if (!item) return 'La génération a échoué. Réessaie.'
  const code = item.code ?? item.error_code
  return ERROR_MESSAGES[code] || item.error || item.message || 'La génération a échoué. Réessaie.'
}

export function formatDate(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('fr-FR', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date)
}

function readingMinutes(fiche) {
  if (!fiche) return 1
  const text = [
    fiche.titre,
    ...(fiche.sections || []).flatMap((section) => [
      section.titre,
      ...(section.notions || []).flatMap((notion) => [
        notion.titre,
        notion.explication,
        ...(notion.points || []),
      ]),
    ]),
    ...(fiche.pieges_frequents || []),
    ...(fiche.checklist || []),
  ]
    .filter(Boolean)
    .join(' ')
  return Math.max(1, Math.ceil(text.length / 1200))
}

export function toDisplayFiche(fiche) {
  if (!fiche) return null
  const notions = (fiche.sections || []).flatMap((section) => section.notions || [])
  const enBref = notions
    .map((notion) => notion.explication)
    .filter(Boolean)
    .join(' ')
    .trim()
  const aRetenir = notions
    .map((notion) => ({
      terme: notion.titre,
      definition: notion.explication || (notion.points || []).join(' ') || '',
    }))
    .filter((item) => item.terme || item.definition)
  const astuce = notions.map((notion) => notion.astuce).find(Boolean) || null

  return {
    titre: fiche.titre,
    matiere: fiche.matiere || '',
    chapitres: fiche.chapitres || [],
    enBref,
    aRetenir,
    astuce,
    pieges: fiche.pieges_frequents || [],
    checklist: fiche.checklist || [],
    tempsLecture: readingMinutes(fiche),
  }
}
