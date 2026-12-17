# Non secret : infra/prod.env. Secret : ~/.config/piano2score/private.env (lu par scripts/deploy.sh).

variable "domain" {
  type    = string
  default = "piano2score.optrail.eu"
}

variable "cloudflare_zone_id" {
  description = "Zone Cloudflare d'optrail.eu (CLOUDFLARE_ZONE_ID de infra/prod.env)."
  type        = string
}

variable "cloudflare_api_token" {
  description = "Jeton Cloudflare limité à Zone.DNS:Edit sur la zone."
  type        = string
  sensitive   = true
}

variable "turnstile_secret" {
  type      = string
  sensitive = true
}

variable "alert_email" {
  description = "Destinataire des alarmes (abonnement SNS à confirmer)."
  type        = string
  sensitive   = true
}

variable "allowed_emails" {
  description = "Adresses autorisées à se connecter, séparées par des virgules (usage personnel et amis)."
  type        = string
  sensitive   = true
}

variable "worker_image" {
  description = "Image du worker : <dépôt ECR>@sha256:<empreinte>, poussée par scripts/deploy.sh."
  type        = string
}

variable "worker_memory_mb" {
  description = "Mémoire du worker. Le CPU suit (≈ 1 vCPU par 1769 Mo) : 5120 Mo ≈ 3 vCPU (docs/deploiement.md §3)."
  type        = number
  default     = 5120
}

variable "max_seconds" {
  description = "Durée audio maximale acceptée (s). 600 s tiennent dans les 15 min de Lambda avec marge (§3)."
  type        = number
  default     = 600
}

variable "jobs_per_day" {
  description = "Tâches par utilisateur et par jour (UTC)."
  type        = number
  default     = 5
}

variable "jobs_per_day_all" {
  description = "Plafond global de tâches par jour : borne la facture (≈ 0,03 $ par tâche de 10 min)."
  type        = number
  default     = 40
}
