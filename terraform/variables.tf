# Everything Terraform needs to know. 2-install-tango.ps1 fills these in from
# ~/.tango/settings.json and the Mac's Keychain (as TF_VAR_... variables),
# so nothing private is ever written into this repo.

# ---------------------------------------------------------------- Cloudflare

variable "cloudflare_account_id" {
  description = "Cloudflare account ID (dashboard → any domain → Overview, right side)."
  type        = string
}

variable "cloudflare_api_token" {
  description = "Cloudflare API token that Terraform uses (tunnel, DNS, Access)."
  type        = string
  sensitive   = true
}

variable "domain" {
  description = "Your domain at Cloudflare, for example komorebi.dev."
  type        = string
}

variable "subdomain" {
  description = "The part before the domain. \"tango\" gives tango.<domain>."
  type        = string
  default     = "tango"
}

# ---------------------------------------------------------------- who may sign in

variable "owner_email" {
  description = "The owner's email. Always allowed in."
  type        = string
}

variable "allowed_emails" {
  description = "Other people allowed in (invite-only mode)."
  type        = list(string)
  default     = []
}

variable "open_signup" {
  description = "true = anyone with an email can sign in (and gets their own Tango)."
  type        = bool
  default     = false
}

# ---------------------------------------------------------------- Tango's own secrets

variable "workers_ai_token" {
  description = "Cloudflare API token that Tango uses for Workers AI (hints, explanations, adding words)."
  type        = string
  sensitive   = true
}

variable "backup_repo" {
  description = "Private GitHub repo for the daily backup, as owner/name. Empty = no backup."
  type        = string
  default     = ""
}

variable "backup_token" {
  description = "GitHub token that can write only to backup_repo."
  type        = string
  sensitive   = true
  default     = ""
}

variable "healthcheck_url" {
  description = "Ping address of an alert service (for example healthchecks.io). Empty = no alerts."
  type        = string
  default     = ""
}

# ---------------------------------------------------------------- the container

variable "repo_url" {
  description = "Where the container downloads Tango's code from."
  type        = string
  default     = "https://github.com/rooibosworks/tango.git"
}

variable "container_cpus" {
  description = "How many CPUs the container may use."
  type        = number
  default     = 1
}

variable "container_memory" {
  description = "How much memory the container may use."
  type        = string
  default     = "512MiB"
}
