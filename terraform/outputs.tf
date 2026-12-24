# What Terraform prints at the end (setup-mac.ps1 reads these too).

output "address" {
  description = "Tango's web address."
  value       = "https://${local.hostname}"
}

output "tunnel_id" {
  description = "The tunnel's ID (for checking it in the Cloudflare dashboard)."
  value       = cloudflare_zero_trust_tunnel_cloudflared.tango.id
}
