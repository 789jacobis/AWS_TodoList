data "terraform_remote_state" "foundation" {
  backend = "s3"
  config = {
    bucket       = var.state_bucket_name
    key          = "aws-todolist/foundation.tfstate"
    region       = "ap-northeast-1"
    use_lockfile = true
  }
}

locals {
  name_prefix = "aws-todolist-demo"
  foundation  = data.terraform_remote_state.foundation.outputs

  common_tags = {
    Project     = "aws-todolist"
    Environment = "demo"
    Layer       = "runtime"
    ManagedBy   = "terraform"
  }
}
