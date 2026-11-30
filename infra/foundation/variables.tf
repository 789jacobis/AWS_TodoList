variable "github_oidc_subject" {
  description = "Exact GitHub OIDC sub claim for this repository's main branch; verify its format before planning."
  type        = string

  validation {
    condition     = can(regex("^repo:[^:*]+:ref:refs/heads/main$", var.github_oidc_subject))
    error_message = "Use the exact repo:OWNER/REPO:ref:refs/heads/main or immutable-ID equivalent, with no wildcard."
  }
}
