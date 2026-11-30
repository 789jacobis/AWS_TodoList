locals {
  name_prefix = "aws-todolist-demo"
  vpc_cidr    = "10.42.0.0/16"

  # The selected AZ names are account-specific. Only the ALB subnet placement
  # spans both AZs; one ECS task and one RDS instance do not provide HA.
  azs = slice(data.aws_availability_zones.available.names, 0, 2)

  public_subnets = {
    a = { az = local.azs[0], cidr = "10.42.0.0/24" }
    b = { az = local.azs[1], cidr = "10.42.1.0/24" }
  }
  private_subnets = {
    a = { az = local.azs[0], cidr = "10.42.10.0/24" }
    b = { az = local.azs[1], cidr = "10.42.11.0/24" }
  }

  ssm_parameter_names = [
    "/aws-todolist/demo/db-password",
    "/aws-todolist/demo/vikunja-secret"
  ]

  common_tags = {
    Project     = "aws-todolist"
    Environment = "demo"
    Layer       = "foundation"
    ManagedBy   = "terraform"
  }
}
