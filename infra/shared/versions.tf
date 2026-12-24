terraform {
  required_version = ">= 1.17.0, < 1.18.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  backend "s3" {
    key          = "aws-todolist/shared.tfstate"
    region       = "ap-northeast-1"
    encrypt      = true
    use_lockfile = true
    # Supply the existing bootstrap bucket name when initializing the backend.
  }
}

provider "aws" {
  region              = "ap-northeast-1"
  allowed_account_ids = [var.aws_account_id]

  default_tags {
    tags = {
      Project   = "aws-todolist"
      Layer     = "shared"
      ManagedBy = "terraform"
    }
  }
}
