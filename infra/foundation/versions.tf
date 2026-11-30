terraform {
  required_version = ">= 1.17.0, < 1.18.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  backend "s3" {
    key          = "aws-todolist/foundation.tfstate"
    region       = "ap-northeast-1"
    use_lockfile = true
    # Supply the bucket name with -backend-config="bucket=..." at init.
  }
}

provider "aws" {
  region = "ap-northeast-1"
}
