resource "aws_vpc" "main" {
  cidr_block           = "10.42.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = { Name = "aws-todolist-shared-vpc" }
}

resource "aws_subnet" "classic_public" {
  vpc_id                  = aws_vpc.main.id
  availability_zone       = var.availability_zone
  cidr_block              = "10.42.0.0/24"
  map_public_ip_on_launch = false

  tags = { Name = "aws-todolist-classic-public" }
}

resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = { Name = "aws-todolist-shared-igw" }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  tags = { Name = "aws-todolist-shared-public-rt" }
}

resource "aws_route" "public_default" {
  route_table_id         = aws_route_table.public.id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.main.id
}

resource "aws_route_table_association" "classic_public" {
  subnet_id      = aws_subnet.classic_public.id
  route_table_id = aws_route_table.public.id
}
