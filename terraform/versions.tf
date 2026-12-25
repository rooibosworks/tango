# Which Terraform and which add-ons ("providers") these files need.
# Terraform's memory of what it made (the state file) is kept on the Mac in
# ~/.tango/, never in this repo: mac/2-install-tango.ps1 tells Terraform where.

terraform {
  required_version = ">= 1.6"

  # Keep the state file on this computer. 2-install-tango.ps1 passes the path.
  backend "local" {}

  required_providers {
    # Talks to Incus (the containers inside Colima's Linux VM).
    incus = {
      source  = "lxc/incus"
      version = "~> 1.2"
    }
    # Talks to Cloudflare (tunnel, address, email-code sign-in).
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 5.0"
    }
    # Makes the tunnel's secret.
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

# Incus: use the "colima" connection that Colima set up for the incus command.
# Its address comes from the incus command's settings; on a Mac those are in
# ~/Library/Application Support/incus (2-install-tango.ps1 sets INCUS_CONF to it).
provider "incus" {
  default_remote = "colima"
  remote {
    name = "colima"
  }
}

# Cloudflare: the token comes from the Mac's Keychain (2-install-tango.ps1).
provider "cloudflare" {
  api_token = var.cloudflare_api_token
}
