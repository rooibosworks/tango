# The Incus part: one storage volume for Tango's data and one container that runs
# Tango, cloudflared, the updater, the daily backup and the alert ping.

locals {
  # The container's files, in this folder's container/ subfolder.
  container_dir = "${path.module}/container"

  # Tango's settings inside the container (/etc/tango/tango.env).
  # Only root can read the file; systemd hands the values to Tango when it starts.
  tango_env = join("\n", [
    "# Written by Terraform (terraform/incus.tf). Changes here are overwritten.",
    "ACCOUNTS_ENABLED=true",
    "ACCOUNTS_SIGNUP_MODE=${var.open_signup ? "open" : "invite"}",
    "OWNER_EMAIL=${lower(var.owner_email)}",
    "ALLOWED_EMAILS=${join(",", [for e in var.allowed_emails : lower(e)])}",
    "ACCOUNTS_LOCAL_DIR=/var/lib/tango/data",
    "CLOUDFLARE_ACCOUNT_ID=${var.cloudflare_account_id}",
    "CLOUDFLARE_API_TOKEN=${var.workers_ai_token}",
    "CF_ACCESS_TEAM_DOMAIN=${data.cloudflare_zero_trust_organization.team.auth_domain}",
    "CF_ACCESS_AUD=${cloudflare_zero_trust_access_application.tango.aud}",
    "",
  ])

  # The tunnel's key, for cloudflared (/etc/tango/cloudflared.env).
  cloudflared_env = "TUNNEL_TOKEN=${data.cloudflare_zero_trust_tunnel_cloudflared_token.tango.token}\n"

  # Settings for the backup and the alert ping (/etc/tango/jobs.env).
  jobs_env = join("\n", [
    "BACKUP_REPO=${var.backup_repo}",
    "BACKUP_TOKEN=${var.backup_token}",
    "HEALTHCHECK_URL=${var.healthcheck_url}",
    "",
  ])

  # Plain files copied into the container as they are: [file in container/, where it goes, mode].
  plain_files = [
    ["tango-setup.sh", "/usr/local/sbin/tango-setup.sh", "0755"],
    ["tango-update.sh", "/usr/local/sbin/tango-update.sh", "0755"],
    ["tango-backup.sh", "/usr/local/sbin/tango-backup.sh", "0755"],
    ["tango-ping.sh", "/usr/local/sbin/tango-ping.sh", "0755"],
    ["tango.service", "/etc/systemd/system/tango.service", "0644"],
    ["cloudflared.service", "/etc/systemd/system/cloudflared.service", "0644"],
    ["tango-update.service", "/etc/systemd/system/tango-update.service", "0644"],
    ["tango-update.timer", "/etc/systemd/system/tango-update.timer", "0644"],
    ["tango-backup.service", "/etc/systemd/system/tango-backup.service", "0644"],
    ["tango-backup.timer", "/etc/systemd/system/tango-backup.timer", "0644"],
    ["tango-ping.service", "/etc/systemd/system/tango-ping.service", "0644"],
    ["tango-ping.timer", "/etc/systemd/system/tango-ping.timer", "0644"],
    ["52tango-upgrades", "/etc/apt/apt.conf.d/52tango-upgrades", "0644"],
  ]

  # A fingerprint of every file above. When any of them changes, the setup runs again.
  files_fingerprint = sha1(join("", concat(
    [for f in local.plain_files : filesha1("${local.container_dir}/${f[0]}")],
    [sha1(local.tango_env), sha1(local.cloudflared_env), sha1(local.jobs_env)],
  )))
}

# Tango's data (tango.db, study logs). Kept apart from the container, so the
# container can be rebuilt without losing anything.
resource "incus_storage_volume" "data" {
  name = "tango-data"
  pool = "default"

  config = {
    # A snapshot every day, each kept for 7 days.
    "snapshots.schedule" = "@daily"
    "snapshots.expiry"   = "7d"
  }
}

# The container that runs everything.
resource "incus_instance" "tango" {
  name  = "tango"
  image = "images:debian/13"
  type  = "container"

  config = {
    # Start again whenever Incus starts (after the Mac or the VM restarts).
    "boot.autostart" = true
    "limits.cpu"     = var.container_cpus
    "limits.memory"  = var.container_memory
  }

  # The data volume, at /var/lib/tango inside the container.
  device {
    name = "data"
    type = "disk"
    properties = {
      pool   = incus_storage_volume.data.pool
      source = incus_storage_volume.data.name
      path   = "/var/lib/tango"
    }
  }

  # The plain files: setup script, services, timers.
  dynamic "file" {
    for_each = local.plain_files
    content {
      source_path        = "${local.container_dir}/${file.value[0]}"
      target_path        = file.value[1]
      mode               = file.value[2]
      create_directories = true
    }
  }

  # The settings files with secrets: readable by root only.
  file {
    content            = local.tango_env
    target_path        = "/etc/tango/tango.env"
    mode               = "0600"
    create_directories = true
  }
  file {
    content            = local.cloudflared_env
    target_path        = "/etc/tango/cloudflared.env"
    mode               = "0600"
    create_directories = true
  }
  file {
    content            = local.jobs_env
    target_path        = "/etc/tango/jobs.env"
    mode               = "0600"
    create_directories = true
  }

  # Wait for the network before running the setup (it downloads things).
  wait_for {
    type = "ipv4"
  }

  # Install and start everything. Runs again whenever a file above changes.
  exec = {
    "10-setup" = {
      command     = ["/usr/local/sbin/tango-setup.sh"]
      environment = { REPO_URL = var.repo_url, FILES_FINGERPRINT = local.files_fingerprint }
      timeout     = "20m"
      trigger     = "on_change"
    }
  }
}
