variable "state_bucket_name" {
  description = "Existing bootstrap S3 bucket that stores Foundation state."
  type        = string

  validation {
    condition     = length(var.state_bucket_name) >= 3 && length(var.state_bucket_name) <= 63 && can(regex("^[a-z0-9][a-z0-9.-]*[a-z0-9]$", var.state_bucket_name))
    error_message = "Provide the existing, lowercase Terraform state bucket name."
  }
}

variable "public_hostname" {
  description = "DNS name controlled by the user and covered by the ACM certificate; no scheme or path."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9.-]*[a-z0-9]$", var.public_hostname)) && length(var.public_hostname) <= 253
    error_message = "Provide a lowercase DNS hostname without https:// or a path."
  }
}

variable "initial_image_digest" {
  description = "SHA256 digest of a tested and scanned image already pushed to the Foundation ECR repository."
  type        = string

  validation {
    condition     = can(regex("^sha256:[0-9a-f]{64}$", var.initial_image_digest))
    error_message = "Use a complete sha256: digest with 64 lowercase hexadecimal characters."
  }
}

variable "postgres_engine_version" {
  description = "A PostgreSQL 17 minor version confirmed orderable for db.t4g.micro in Tokyo before plan."
  type        = string

  validation {
    condition     = can(regex("^17\\.[0-9]+$", var.postgres_engine_version))
    error_message = "Use a confirmed PostgreSQL 17 minor version, such as 17.x."
  }
}

variable "restore_snapshot_identifier" {
  description = "Optional, previously verified manual RDS snapshot ID; null creates a new empty DB."
  type        = string
  default     = null

  validation {
    condition     = var.restore_snapshot_identifier == null || can(regex("^[A-Za-z][A-Za-z0-9-]{0,253}[A-Za-z0-9]$", var.restore_snapshot_identifier))
    error_message = "Provide a valid manual RDS snapshot identifier, or leave this null."
  }
}
