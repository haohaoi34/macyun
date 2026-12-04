# Sourced by backup.sh and restore.sh: points rclone's remote "offsite:" at the off-site bucket from deploy/.env.
# Cloudflare R2 (the default): BACKUP_R2_ACCOUNT_ID + bucket + an R2 API token's Access Key ID and Secret Access Key.
# Any other S3-compatible storage: BACKUP_S3_ENDPOINT instead of the account id.
# Sets OFFSITE_BUCKET and OFFSITE_PREFIX; OFFSITE_BUCKET stays empty when no off-site storage is configured.
offsite_setup() {
  OFFSITE_BUCKET=$(val BACKUP_S3_BUCKET)
  OFFSITE_PREFIX=$(val BACKUP_S3_PREFIX)
  OFFSITE_PREFIX=${OFFSITE_PREFIX:-macyun/}
  [ -n "$OFFSITE_BUCKET" ] || return 0
  local endpoint account
  endpoint=$(val BACKUP_S3_ENDPOINT)
  account=$(val BACKUP_R2_ACCOUNT_ID)
  if [ -z "$endpoint" ] && [ -n "$account" ]; then
    endpoint="https://$account.r2.cloudflarestorage.com"
  fi
  export RCLONE_CONFIG_OFFSITE_TYPE=s3
  case "$endpoint" in
    *.r2.cloudflarestorage.com*) export RCLONE_CONFIG_OFFSITE_PROVIDER=Cloudflare RCLONE_CONFIG_OFFSITE_REGION=auto ;;
    *) export RCLONE_CONFIG_OFFSITE_PROVIDER=Other
       RCLONE_CONFIG_OFFSITE_REGION=$(val BACKUP_S3_REGION); export RCLONE_CONFIG_OFFSITE_REGION ;;
  esac
  RCLONE_CONFIG_OFFSITE_ENDPOINT=$endpoint
  RCLONE_CONFIG_OFFSITE_ACCESS_KEY_ID=$(val BACKUP_S3_ACCESS_KEY)
  RCLONE_CONFIG_OFFSITE_SECRET_ACCESS_KEY=$(val BACKUP_S3_SECRET_KEY)
  # R2 tokens limited to one bucket may not look the bucket up: skip that check (R2's documented rclone setting).
  RCLONE_CONFIG_OFFSITE_NO_CHECK_BUCKET=true
  export RCLONE_CONFIG_OFFSITE_ENDPOINT RCLONE_CONFIG_OFFSITE_ACCESS_KEY_ID RCLONE_CONFIG_OFFSITE_SECRET_ACCESS_KEY \
         RCLONE_CONFIG_OFFSITE_NO_CHECK_BUCKET
}
