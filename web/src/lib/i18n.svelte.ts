// Français / anglais, sans dépendance. Langue : choix mémorisé (localStorage) > navigator.languages > en.
// `fr` fait foi : `en` est typé `Dict`, une clé manquante ou en trop est une erreur TypeScript.

export type Lang = 'fr' | 'en'
export const LANGS: Lang[] = ['fr', 'en']
const KEY = 'p2s-lang'

/** Langue choisie, sinon la première de `languages` qui commence par fr ou en, sinon en. */
export function detect(languages: readonly string[], stored: string | null): Lang {
  if (stored === 'fr' || stored === 'en') return stored
  for (const l of languages) {
    const p = l.toLowerCase()
    if (p.startsWith('fr')) return 'fr'
    if (p.startsWith('en')) return 'en'
  }
  return 'en'
}

function stored(): string | null {
  try {
    return globalThis.localStorage?.getItem(KEY) ?? null
  } catch {
    return null // stockage refusé (navigation privée stricte)
  }
}

const browser = typeof navigator !== 'undefined' ? (navigator.languages ?? [navigator.language]) : []
export const i18n = $state<{ lang: Lang }>({ lang: detect(browser, stored()) })

/** Dictionnaire de la langue courante (réactif dans les composants). */
export function t(): Dict {
  return DICTS[i18n.lang]
}

export function setLang(lang: Lang, remember = true) {
  i18n.lang = lang
  if (remember)
    try {
      localStorage.setItem(KEY, lang)
    } catch {
      /* choix non mémorisé */
    }
  applyDocument()
}

/** <html lang>, titre et description de la page. */
export function applyDocument() {
  if (typeof document === 'undefined') return
  const d = t()
  document.documentElement.lang = i18n.lang
  document.title = d.meta.title
  document.querySelector('meta[name="description"]')?.setAttribute('content', d.meta.description)
}

/** Locale Intl de chaque langue. */
export const LOCALES: Record<Lang, string> = { fr: 'fr-FR', en: 'en-GB' }

const fr = {
  meta: {
    title: 'piano2score : du piano à la partition',
    description: 'piano2score : un enregistrement de piano devient une partition (PDF, MusicXML, MIDI).',
  },
  app: {
    skip: 'Aller au contenu',
    home: 'piano2score, accueil',
    logout: 'Déconnexion',
    unreachable: 'Impossible de joindre piano2score. Vérifie ta connexion puis recharge la page.',
    loading: 'Chargement…',
    personal: 'Usage personnel et non commercial',
    legal: 'Mentions légales et licences',
    language: 'Langue',
  },
  units: { mb: 'Mo', hours: (h: number) => `${h} h` },
  file: {
    badFormat: 'Format non pris en charge : envoie un fichier audio ou vidéo (mp3, wav, m4a, mp4…).',
    tooBig: (size: string, max: string) => `Fichier trop lourd (${size}, maximum ${max}).`,
    tooLong: (d: string, max: string) =>
      `Enregistrement trop long (${d}, maximum ${max}). Coupe-le en plusieurs morceaux.`,
  },
  status: {
    awaiting_upload: 'Envoi en cours',
    queued: 'En file d’attente',
    running: 'Calcul en cours',
    done: 'Prête',
    failed: 'Échec',
    expired: 'Expirée',
  },
  jobErrors: {
    too_long: 'Enregistrement trop long.',
    unreadable: 'Fichier illisible ou sans piste audio.',
    timeout: 'Le calcul a pris trop de temps. Essaie un extrait plus court.',
    internal: 'Le calcul a échoué. Réessaie, ou essaie un autre enregistrement.',
    upload_missing: 'Le fichier n’est jamais arrivé.',
    expired: 'La file d’attente était trop longue. Relance plus tard.',
  },
  errors: {
    network: 'Pas de réseau. Vérifie ta connexion et réessaie.',
    internal: 'Quelque chose a cassé de notre côté. Réessaie dans un instant.',
    unauthenticated: 'Ta session a expiré : reconnecte-toi.',
    bad_origin: 'Requête refusée. Recharge la page.',
    bot_check_failed: 'La vérification anti-robot a échoué. Refais-la puis réessaie.',
    not_found: 'Introuvable. Le lien est peut-être faux ou périmé.',
    rate_limited: 'Trop de tentatives. Patiente un peu avant de réessayer.',
    quota_exceeded: 'Tu as atteint ton nombre de partitions pour aujourd’hui. Reviens demain.',
    ip_quota_exceeded: 'Trop de partitions ont déjà été créées depuis ce réseau aujourd’hui. Reviens demain.',
    service_busy:
      'Le service a atteint son plafond de partitions pour aujourd’hui, tous visiteurs confondus. Reviens demain.',
    too_large: 'Fichier trop lourd.',
    too_long: 'Enregistrement trop long.',
    upload_missing: 'Le fichier n’est pas arrivé. Recommence l’envoi.',
    upload_failed: 'L’envoi du fichier a échoué. Réessaie.',
    job_running: 'Calcul en cours : attends la fin pour supprimer.',
    invalid: 'Saisie invalide.',
  },
  fields: {
    email: 'Cette adresse email ne semble pas valide.',
    filename: 'Format non pris en charge (audio ou vidéo : mp3, wav, flac, ogg, m4a, mp4, mov, webm…).',
    title: 'Titre trop long (120 caractères au plus).',
    composer: 'Compositeur trop long (120 caractères au plus).',
    t: 'Ce lien n’est plus valable (15 minutes, une seule fois). Redemande un lien.',
  },
  turnstile: {
    failed: 'La vérification anti-robot ne se charge pas. Vérifie ta connexion puis recharge la page.',
  },
  home: {
    title: 'Nouvelle partition',
    intro: 'Envoie un enregistrement de piano solo : quelques minutes plus tard, tu récupères la partition en PDF, en MusicXML et en MIDI.',
    noAccount: ' Sans compte ni email.',
    limits: (max: string, hours: number) =>
      `Piano solo, audio ou vidéo, ${max} au plus. Le calcul prend à peu près la durée de l’enregistrement. Tes fichiers sont supprimés au bout de ${hours} h.`,
    recording: 'Enregistrement',
    change: 'changer de fichier',
    choose: 'Choisir un fichier ou le déposer ici',
    formats: 'MP3, WAV, M4A, FLAC, MP4…',
    titleLabel: 'Titre',
    composerLabel: 'Compositeur',
    optional: '(facultatif)',
    titlePlaceholder: 'Prélude op. 28 n° 4',
    composerPlaceholder: 'Frédéric Chopin',
    uploading: 'Envoi du fichier',
    sending: 'Envoi…',
    submit: 'Créer la partition',
    noneLeft: 'Plus de partition possible aujourd’hui : reviens demain.',
    left: (n: number) => `Encore ${n} aujourd’hui.`,
    mine: 'Mes partitions',
    untitled: 'Sans titre',
  },
  job: {
    recordingOf: (d: string) => `enregistrement de ${d}`,
    waiting: 'En attente d’un calculateur libre…',
    waitingLabel: 'En attente',
    running: 'Transcription, partition, gravure…',
    eta: (d: string) => `environ ${d} au total.`,
    progress: 'Avancement estimé',
    notArrived: 'Le fichier n’est pas encore arrivé.',
    canClose: 'Tu peux fermer cette page : la partition t’attendra ici.',
    pdf: 'Télécharger le PDF',
    fallback: 'Partition de secours (moteur simplifié) : le rythme est approximatif.',
    review: 'Certains passages sont incertains (mesure, rythme) : relis avant de jouer.',
    previewAlt: 'Aperçu de la première page de la partition',
    until: (date: string) => `Fichiers disponibles jusqu’au ${date}, puis supprimés.`,
    gone: 'Les fichiers de cette partition ont été supprimés.',
    confirmDelete: 'Supprimer cette partition et ses fichiers ?',
    delete: 'Supprimer',
    back: '← Mes partitions',
  },
  login: {
    checkMail: 'Regarde tes mails',
    sentIf: 'Si',
    sentRest: 'fait partie des adresses invitées, un lien de connexion vient de partir.',
    validity: 'Il est valable 15 minutes, et une seule fois.',
    spam: 'Rien dans la boîte de réception ? Regarde les spams, ou demande une invitation.',
    wait: (s: number) => `Tu pourras redemander un lien dans ${s} s.`,
    resend: 'Renvoyer un lien',
    title: 'Du piano à la partition',
    intro: 'Envoie un enregistrement de piano solo (audio ou vidéo, 10 minutes au plus) : tu récupères quelques minutes plus tard une partition en PDF, en MusicXML et en MIDI.',
    private: 'Service privé, sur invitation, pour un usage personnel et non commercial.',
    email: 'Ton email',
    hint: 'Pas de mot de passe : on t’envoie un lien pour te connecter.',
    sending: 'Envoi…',
    submit: 'Recevoir mon lien',
  },
  connect: {
    title: 'Connexion',
    incomplete: 'Ce lien est incomplet. Redemande un lien de connexion.',
    oneClick: 'Un clic et tu es dedans.',
    busy: 'Connexion…',
    submit: 'Me connecter',
    again: 'Redemander un lien',
  },
  notFound: { title: 'Page introuvable', back: 'Retour à l’accueil' },
  legal: {
    title: 'Mentions légales et licences',
    // HTML statique (pas de saisie utilisateur), affiché avec {@html}.
    sections: [
      {
        h: 'Le service',
        p: [
          'piano2score est un démonstrateur, sans compte, sans publicité ni paiement, réservé à un usage personnel et <strong>non commercial</strong>. Éditeur : Optrail (optrail.eu). Hébergement : Amazon Web Services EMEA SARL (région eu-north-1, Stockholm) ; DNS : Cloudflare.',
        ],
      },
      {
        h: 'Tes fichiers',
        p: [
          'Tu n’envoies que des enregistrements que tu as le droit d’utiliser. Le fichier envoyé est supprimé dès la fin du calcul (au plus tard sous 24 h) ; la partition, le MusicXML, le MIDI et l’aperçu sont supprimés au bout de 48 h (72 h au plus), ou tout de suite si tu cliques sur « Supprimer ». Rien n’est conservé ni réutilisé, aucun entraînement n’est fait sur tes fichiers. Les journaux techniques (14 jours) ne contiennent ni adresse IP, ni identifiant, ni nom de fichier.',
        ],
      },
      {
        h: 'Cookie et limites',
        p: [
          'Pas de compte ni d’email : un cookie technique (<code>__Host-p2s</code>, 30 jours, sans publicité ni mesure d’audience) contient un identifiant tiré au hasard et signé, qui sert seulement à retrouver « Mes partitions ». Il ne dit rien de toi ; l’effacer fait perdre l’accès à tes partitions en cours. Il est strictement nécessaire au service, d’où l’absence de bandeau de consentement. Le choix de langue (FR | EN) est gardé dans le stockage local du navigateur, sans rien envoyer.',
          'Pour éviter les abus, le nombre de partitions est plafonné par jour : par cookie, par adresse IP et pour l’ensemble du service. L’adresse IP n’est jamais enregistrée en clair : seule une empreinte salée (HMAC) sert de compteur, effacé au bout de 48 h. La création d’une partition passe par une vérification anti-robot Cloudflare Turnstile (cloudflare.com), qui reçoit ton adresse IP à cette occasion.',
        ],
      },
    ],
    modelsTitle: 'Modèles et logiciels',
    models: [
      'Transcription : Transkun (Yujia Yan, code MIT) ; poids entraînés sur MAESTRO (CC BY-NC-SA 4.0) : usage non commercial.',
      'Partition : DuET (Wei Zeng et al.) ; poids sous licence CC BY-NC 4.0 : usage non commercial.',
      'Temps et mesures : Beat This! et Explore This! (CPJKU, code MIT).',
      'Gravure : Verovio (LGPL-3.0), music21 (BSD), ONNX Runtime (MIT), PyTorch (BSD).',
    ],
    disclaimer:
      'La partition produite est une transcription automatique : elle contient des erreurs et doit être relue. Les droits sur l’œuvre et l’interprétation restent ceux de leurs titulaires.',
    back: '← Accueil',
  },
}

export type Dict = typeof fr

const en: Dict = {
  meta: {
    title: 'piano2score: from piano to sheet music',
    description: 'piano2score: a piano recording becomes sheet music (PDF, MusicXML, MIDI).',
  },
  app: {
    skip: 'Skip to content',
    home: 'piano2score, home',
    logout: 'Log out',
    unreachable: 'Can’t reach piano2score. Check your connection, then reload the page.',
    loading: 'Loading…',
    personal: 'Personal, non-commercial use',
    legal: 'Legal notice and licences',
    language: 'Language',
  },
  units: { mb: 'MB', hours: (h: number) => `${h} hours` },
  file: {
    badFormat: 'Unsupported format: upload an audio or video file (mp3, wav, m4a, mp4…).',
    tooBig: (size: string, max: string) => `File too large (${size}, maximum ${max}).`,
    tooLong: (d: string, max: string) => `Recording too long (${d}, maximum ${max}). Split it into several parts.`,
  },
  status: {
    awaiting_upload: 'Uploading',
    queued: 'Queued',
    running: 'Processing',
    done: 'Ready',
    failed: 'Failed',
    expired: 'Expired',
  },
  jobErrors: {
    too_long: 'Recording too long.',
    unreadable: 'Unreadable file, or no audio track.',
    timeout: 'Processing took too long. Try a shorter excerpt.',
    internal: 'Processing failed. Try again, or try another recording.',
    upload_missing: 'The file never arrived.',
    expired: 'The queue was too long. Try again later.',
  },
  errors: {
    network: 'No network. Check your connection and try again.',
    internal: 'Something broke on our side. Try again in a moment.',
    unauthenticated: 'Your session has expired: sign in again.',
    bad_origin: 'Request refused. Reload the page.',
    bot_check_failed: 'The anti-bot check failed. Do it again, then retry.',
    not_found: 'Not found. The link may be wrong or out of date.',
    rate_limited: 'Too many attempts. Wait a little before trying again.',
    quota_exceeded: 'You’ve reached your number of scores for today. Come back tomorrow.',
    ip_quota_exceeded: 'Too many scores have already been created from this network today. Come back tomorrow.',
    service_busy: 'The service has reached its daily limit of scores, across all visitors. Come back tomorrow.',
    too_large: 'File too large.',
    too_long: 'Recording too long.',
    upload_missing: 'The file didn’t arrive. Upload it again.',
    upload_failed: 'The upload failed. Try again.',
    job_running: 'Still processing: wait until it’s finished to delete it.',
    invalid: 'Invalid input.',
  },
  fields: {
    email: 'This email address doesn’t look valid.',
    filename: 'Unsupported format (audio or video: mp3, wav, flac, ogg, m4a, mp4, mov, webm…).',
    title: 'Title too long (120 characters at most).',
    composer: 'Composer too long (120 characters at most).',
    t: 'This link is no longer valid (15 minutes, single use). Ask for a new one.',
  },
  turnstile: {
    failed: 'The anti-bot check won’t load. Check your connection, then reload the page.',
  },
  home: {
    title: 'New score',
    intro: 'Upload a solo piano recording: a few minutes later, you get the score as PDF, MusicXML and MIDI.',
    noAccount: ' No account, no email.',
    limits: (max: string, hours: number) =>
      `Solo piano, audio or video, ${max} at most. Processing takes about as long as the recording. Your files are deleted after ${hours} hours.`,
    recording: 'Recording',
    change: 'change file',
    choose: 'Choose a file or drop it here',
    formats: 'MP3, WAV, M4A, FLAC, MP4…',
    titleLabel: 'Title',
    composerLabel: 'Composer',
    optional: '(optional)',
    titlePlaceholder: 'Prelude Op. 28 No. 4',
    composerPlaceholder: 'Frédéric Chopin',
    uploading: 'Uploading file',
    sending: 'Uploading…',
    submit: 'Create the score',
    noneLeft: 'No more scores today: come back tomorrow.',
    left: (n: number) => `${n} left today.`,
    mine: 'My scores',
    untitled: 'Untitled',
  },
  job: {
    recordingOf: (d: string) => `${d} recording`,
    waiting: 'Waiting for a free worker…',
    waitingLabel: 'Waiting',
    running: 'Transcribing, scoring, engraving…',
    eta: (d: string) => `about ${d} in total.`,
    progress: 'Estimated progress',
    notArrived: 'The file hasn’t arrived yet.',
    canClose: 'You can close this page: your score will be waiting here.',
    pdf: 'Download PDF',
    fallback: 'Fallback score (simplified engine): the rhythm is approximate.',
    review: 'Some passages are uncertain (meter, rhythm): check them before playing.',
    previewAlt: 'Preview of the first page of the score',
    until: (date: string) => `Files available until ${date}, then deleted.`,
    gone: 'The files for this score have been deleted.',
    confirmDelete: 'Delete this score and its files?',
    delete: 'Delete',
    back: '← My scores',
  },
  login: {
    checkMail: 'Check your email',
    sentIf: 'If',
    sentRest: 'is on the invitation list, a sign-in link is on its way.',
    validity: 'It is valid for 15 minutes, and only once.',
    spam: 'Nothing in your inbox? Check your spam folder, or ask for an invitation.',
    wait: (s: number) => `You can ask for a new link in ${s} s.`,
    resend: 'Send a new link',
    title: 'From piano to sheet music',
    intro: 'Upload a solo piano recording (audio or video, 10 minutes at most): a few minutes later, you get the score as PDF, MusicXML and MIDI.',
    private: 'Private service, by invitation, for personal and non-commercial use.',
    email: 'Your email',
    hint: 'No password: we send you a link to sign in.',
    sending: 'Sending…',
    submit: 'Get my link',
  },
  connect: {
    title: 'Sign in',
    incomplete: 'This link is incomplete. Ask for a new sign-in link.',
    oneClick: 'One click and you’re in.',
    busy: 'Signing in…',
    submit: 'Sign me in',
    again: 'Ask for a new link',
  },
  notFound: { title: 'Page not found', back: 'Back to home' },
  legal: {
    title: 'Legal notice and licences',
    sections: [
      {
        h: 'The service',
        p: [
          'piano2score is a demonstrator, with no account, no advertising and no payment, for personal and <strong>non-commercial</strong> use only. Publisher: Optrail (optrail.eu). Hosting: Amazon Web Services EMEA SARL (eu-north-1 region, Stockholm); DNS: Cloudflare.',
        ],
      },
      {
        h: 'Your files',
        p: [
          'Only upload recordings you have the right to use. The uploaded file is deleted as soon as processing ends (within 24 hours at the latest); the score, MusicXML, MIDI and preview are deleted after 48 hours (72 hours at most), or immediately if you click “Delete”. Nothing is kept or reused, and no training is done on your files. Technical logs (14 days) contain no IP address, no identifier and no file name.',
        ],
      },
      {
        h: 'Cookie and limits',
        p: [
          'No account and no email: a technical cookie (<code>__Host-p2s</code>, 30 days, no advertising or audience measurement) holds a random, signed identifier used only to find “My scores” again. It says nothing about you; deleting it loses access to your current scores. It is strictly necessary for the service, hence no consent banner. Your language choice (FR | EN) is kept in the browser’s local storage, without sending anything.',
          'To prevent abuse, the number of scores is capped per day: per cookie, per IP address and for the whole service. The IP address is never stored in clear: only a salted fingerprint (HMAC) is used as a counter, deleted after 48 hours. Creating a score goes through a Cloudflare Turnstile anti-bot check (cloudflare.com), which receives your IP address at that point.',
        ],
      },
    ],
    modelsTitle: 'Models and software',
    models: [
      'Transcription: Transkun (Yujia Yan, MIT code); weights trained on MAESTRO (CC BY-NC-SA 4.0): non-commercial use.',
      'Score: DuET (Wei Zeng et al.); weights under CC BY-NC 4.0 licence: non-commercial use.',
      'Beats and bars: Beat This! and Explore This! (CPJKU, MIT code).',
      'Engraving: Verovio (LGPL-3.0), music21 (BSD), ONNX Runtime (MIT), PyTorch (BSD).',
    ],
    disclaimer:
      'The score produced is an automatic transcription: it contains errors and must be checked. Rights in the work and the performance remain with their holders.',
    back: '← Home',
  },
}

export const DICTS: Record<Lang, Dict> = { fr, en }
