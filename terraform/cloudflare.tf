# The Cloudflare part: a tunnel from the container to Cloudflare, the web
# address, and the email-code sign-in in front of it (Cloudflare Access).

locals {
  # The full web address, for example tango.komorebi.dev.
  hostname = "${var.subdomain}.${var.domain}"

  # Everyone allowed in: the owner plus the invited emails (no repeats).
  invited = distinct([for e in concat([var.owner_email], var.allowed_emails) : lower(e)])
}

# The domain (Cloudflare calls it a zone).
data "cloudflare_zone" "domain" {
  filter = {
    name = var.domain
  }
}

# Your Zero Trust "team" (its sign-in address, like yourteam.cloudflareaccess.com).
data "cloudflare_zero_trust_organization" "team" {
  account_id = var.cloudflare_account_id
}

# ---------------------------------------------------------------- the tunnel

# The tunnel's secret, made once and kept in the state file.
resource "random_bytes" "tunnel_secret" {
  length = 32
}

# The tunnel itself. cloudflared in the container connects out to it.
resource "cloudflare_zero_trust_tunnel_cloudflared" "tango" {
  account_id    = var.cloudflare_account_id
  name          = "tango"
  config_src    = "cloudflare"
  tunnel_secret = random_bytes.tunnel_secret.base64
}

# The key cloudflared needs to run this tunnel.
data "cloudflare_zero_trust_tunnel_cloudflared_token" "tango" {
  account_id = var.cloudflare_account_id
  tunnel_id  = cloudflare_zero_trust_tunnel_cloudflared.tango.id
}

# Where the tunnel sends visitors: Tango inside the container. cloudflared also
# checks Cloudflare's sign-in token on every request, so nothing reaches Tango
# without signing in.
resource "cloudflare_zero_trust_tunnel_cloudflared_config" "tango" {
  account_id = var.cloudflare_account_id
  tunnel_id  = cloudflare_zero_trust_tunnel_cloudflared.tango.id

  config = {
    ingress = [
      {
        hostname = local.hostname
        service  = "http://localhost:8000"
        origin_request = {
          access = {
            required  = true
            team_name = split(".", data.cloudflare_zero_trust_organization.team.auth_domain)[0]
            aud_tag   = [cloudflare_zero_trust_access_application.tango.aud]
          }
        }
      },
      # Anything else: "not found".
      {
        service = "http_status:404"
      },
    ]
  }
}

# The web address points at the tunnel.
resource "cloudflare_dns_record" "tango" {
  zone_id = data.cloudflare_zone.domain.zone_id
  name    = local.hostname
  type    = "CNAME"
  content = "${cloudflare_zero_trust_tunnel_cloudflared.tango.id}.cfargotunnel.com"
  proxied = true
  ttl     = 1
  comment = "Tango (Terraform, terraform/cloudflare.tf)"
}

# ---------------------------------------------------------------- sign-in

# Sign-in by a code sent to your email (Cloudflare's "One-time PIN").
# If your account already has one, 2-install-tango.ps1 adopts it instead of making a second.
resource "cloudflare_zero_trust_access_identity_provider" "email_code" {
  account_id = var.cloudflare_account_id
  name       = "Email code"
  type       = "onetimepin"
  config     = {}
}

# Who may sign in: the invited emails, or everyone when sign-up is open.
resource "cloudflare_zero_trust_access_policy" "tango" {
  account_id = var.cloudflare_account_id
  name       = "Tango users"
  decision   = "allow"
  include = var.open_signup ? [{ everyone = {} }] : [
    for e in local.invited : { email = { email = e } }
  ]
}

# The sign-in page in front of the web address.
resource "cloudflare_zero_trust_access_application" "tango" {
  account_id = var.cloudflare_account_id
  name       = "Tango"
  type       = "self_hosted"
  domain     = local.hostname

  # Stay signed in for a month (the longest Cloudflare allows).
  session_duration = "730h"

  # Go straight to the email-code page.
  allowed_idps              = [cloudflare_zero_trust_access_identity_provider.email_code.id]
  auto_redirect_to_identity = true
  app_launcher_visible      = false

  policies = [
    {
      id         = cloudflare_zero_trust_access_policy.tango.id
      precedence = 1
    },
  ]
}
