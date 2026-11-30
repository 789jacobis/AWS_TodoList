# The value is read only during the operation and is not stored in Terraform
# state. The SSM Standard SecureString is created manually outside Terraform.
ephemeral "aws_ssm_parameter" "db_password" {
  arn = local.foundation.ssm_parameter_arns.db_password
}

resource "aws_db_instance" "main" {
  identifier     = "${local.name_prefix}-db"
  instance_class = "db.t4g.micro"

  # A snapshot restore inherits its engine, DB name, user, password and size.
  snapshot_identifier = var.restore_snapshot_identifier
  engine              = var.restore_snapshot_identifier == null ? "postgres" : null
  engine_version      = var.restore_snapshot_identifier == null ? var.postgres_engine_version : null
  db_name             = var.restore_snapshot_identifier == null ? "vikunja" : null
  username            = var.restore_snapshot_identifier == null ? "vikunja" : null
  password_wo         = var.restore_snapshot_identifier == null ? ephemeral.aws_ssm_parameter.db_password.value : null
  password_wo_version = var.restore_snapshot_identifier == null ? 1 : null
  allocated_storage   = var.restore_snapshot_identifier == null ? 20 : null
  storage_type        = var.restore_snapshot_identifier == null ? "gp3" : null
  storage_encrypted   = var.restore_snapshot_identifier == null ? true : null

  db_subnet_group_name    = local.foundation.db_subnet_group_name
  vpc_security_group_ids  = [local.foundation.security_group_ids.db]
  publicly_accessible     = false
  multi_az                = false
  backup_retention_period = 1
  copy_tags_to_snapshot   = true

  # The documented shutdown procedure verifies a manual snapshot before
  # deliberately disabling deletion protection and destroying this root.
  deletion_protection = true
  skip_final_snapshot = true

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-db" })
}
