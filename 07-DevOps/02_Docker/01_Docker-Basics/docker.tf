terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.75.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}

locals {
  mytag = "techpro"
}

data "aws_ami" "ubuntu_latest" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd*/ubuntu-*-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

variable "ec2_type" {
  type    = string
  default = "t2.medium"
}

variable "key_name" {
  type    = string
  default = "radwin"
}

resource "aws_instance" "tf-ec2" {
  ami                    = data.aws_ami.ubuntu_latest.id
  instance_type          = var.ec2_type
  vpc_security_group_ids = [aws_security_group.docker_sg.id]
  key_name               = var.key_name

  user_data = <<-EOF
    #!/bin/bash

    apt-get update -y
    apt-get install -y curl

    curl -fsSL https://get.docker.com -o /tmp/get-docker.sh
    sh /tmp/get-docker.sh

    groupadd -f docker
    usermod -aG docker ubuntu

    systemctl enable docker
    systemctl start docker
  EOF

  user_data_replace_on_change = true

  tags = {
    Name = "${local.mytag}-docker"
  }
}

resource "aws_security_group" "docker_sg" {
  name        = "docker-sg"
  description = "Security group for Docker EC2 instance"

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

output "ec2_public_ip" {
  value = aws_instance.tf-ec2.public_ip
}


output "ssh-connection-command" {
  value = "ssh -i ${var.key_name}.pem ubuntu@${aws_instance.tf-ec2.public_ip}"
}