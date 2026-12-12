# Hands-on Terraform-03: Terraform Data Sources, Remote Backend and Provisioners

The purpose of this hands-on training is to teach students how to use Terraform data sources, configure remote state with Amazon S3, and demonstrate Terraform provisioners.

## Learning Outcomes

At the end of this hands-on training, students will be able to:

- Query existing AWS resources using Terraform data sources.
- Create an encrypted, versioned S3 backend and migrate local state to it.
- Demonstrate native S3 state locking.
- Use `local-exec`, `remote-exec` and `file` provisioners and explain their limitations.

## Prerequisites

```bash
terraform version
aws sts get-caller-identity
aws configure list
```
## Outline

- Part 1 – Terraform Data Sources
- Part 2 – Remote Backend
- Part 3 – Terraform Provisioners

## Part 1 – Terraform Data Sources

Reference: [Terraform Data Sources](https://developer.hashicorp.com/terraform/language/data-sources)

Data sources allow Terraform to retrieve existing information from a provider and use it elsewhere in the configuration. A data source reads information; it does not create or manage the queried resource.

### Step 1 – Create an AMI from an existing EC2 instance

1. Open the EC2 console in `us-east-1` and select your existing lab EC2 instance. Confirm that its architecture is x86_64.
2. Choose **Actions → Image and templates → Create image**.
3. Enter `my-ami` as the image name and create the image. Use a unique name and update the filter below if another image already uses this name in your account and Region.
4. Under **Images → AMIs**, select **Owned by me** and wait until the AMI status is **Available**. Note its AMI ID and associated EBS snapshot IDs for cleanup.

> The image creation process may reboot the source instance. Use a disposable training instance, not a production server.

### Step 2 – Configure Terraform

Create a lab root directory and a working directory. If you already have a classroom `terraform-aws` project, use its existing directory and state instead of overwriting unrelated resources.

```bash
mkdir -p terraform-03/terraform-aws
cd terraform-03/terraform-aws
touch main.tf
```

Add the following to `main.tf`:

```go
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.26.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}

locals {
  mytag = "Techpro-local-name"
}

data "aws_ami" "tf_ami" {
  most_recent = true
  owners      = ["self"]

  filter {
    name   = "name"
    values = ["my-ami"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }

  filter {
    name   = "architecture"
    values = ["x86_64"]
  }

variable "ec2_type" {
  type    = string
  default = "t3.micro"
}

resource "aws_instance" "tf-ec2" {
  ami           = data.aws_ami.tf_ami.id
  instance_type = var.ec2_type
  key_name      = "techpro"
  tags = {
    Name = "${local.mytag}-this-is-from-my-ami"
  }
}

output "selected_ami_id" {
  value = data.aws_ami.tf_ami.id
}
```

- `owners = ["self"]` limits the search to AMIs owned by your account.
- The filters select the intended available x86_64 HVM image, compatible with `t3.micro`.
- `data.aws_ami.tf_ami.id` passes the AMI ID to the EC2 resource.

### Step 3 – Initialize and deploy

```bash
terraform init
terraform fmt
terraform validate
terraform plan
terraform apply -auto-approve
```

```bash
terraform output selected_ami_id
terraform state list
```

Check the EC2 instance's AMI ID in the AWS console. It should match the AMI returned by the data source.

**Keep the instance and local `terraform.tfstate` for Part 2** so that you can do migration of real infrastructure state. If you stop after Part 1, run `terraform destroy`, then deregister the lab AMI and remove its associated lab snapshots as described in the cleanup section.

Explore other data sources such as VPCs, subnets and EBS snapshots in the [AWS provider documentation](https://registry.terraform.io/providers/hashicorp/aws/6.26.0/docs).

## Part 2 – Terraform Remote State (Remote Backend)

References:

- [Terraform Backend Configuration](https://developer.hashicorp.com/terraform/language/backend)
- [Amazon S3 Backend](https://developer.hashicorp.com/terraform/language/backend/s3)

A backend determines how Terraform stores and accesses its state. Some backends also support remote execution. The default local backend stores state in a local file named `terraform.tfstate`. The S3 backend stores state in S3; Terraform commands still execute on the machine running Terraform.

State can contain sensitive information. Remote state should be encrypted, access-controlled, versioned and protected against concurrent writes.

**Native S3 state locking:** Terraform uses a separate `.tflock` object while an operation holds the state lock. DynamoDB-based locking is deprecated and is not needed for this lab.

```text
Terraform runner A ──┐
                     ├── S3 backend: dev/terraform.tfstate
Terraform runner B ──┘               dev/terraform.tfstate.tflock (temporary lock)
```

### Step 1 – Create the S3 backend infrastructure

Use a separate Terraform project to create the backend bucket. The bucket must exist before it can be used as a backend. Keep the bootstrap project's state local and secure.

From the `terraform-aws` directory:

```bash
cd ..
mkdir -p s3-backend
cd s3-backend
touch backend.tf
```

The directory structure should be:

```text
terraform-03/
├── s3-backend/
│   └── backend.tf
└── terraform-aws/
    ├── main.tf
    └── terraform.tfvars
```

Choose one globally unique bucket name, for example `tf-remote-s3-techpro-123456789012-alex` (replace the account number and suffix with your own values). Use the same name in all following steps. S3 bucket names must follow S3 naming rules.

Add to `s3-backend/backend.tf`:

```go
terraform {

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.26.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}


resource "aws_s3_bucket" "tf-remote-state" {
  bucket        = "tf-remote-s3-bucket-techpro-changehere"
  force_destroy = true # Normally it must be false. Because if we delete s3 mistakenly, we lose all of the states.
}

resource "aws_s3_bucket_server_side_encryption_configuration" "mybackend" {
  bucket = aws_s3_bucket.tf-remote-state.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "versioning_backend_s3" {
  bucket = aws_s3_bucket.tf-remote-state.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "backend" {
  bucket = aws_s3_bucket.tf-remote-state.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

output "backend_bucket_name" {
  value = aws_s3_bucket.tf-remote-state.id
}
```

Create `s3-backend/terraform.tfvars` with your chosen bucket name:

```hcl
backend_bucket_name = "tf-remote-s3-techpro-123456789012-alex"
```

```bash
terraform init
terraform fmt
terraform validate
terraform plan
terraform apply
terraform output -raw backend_bucket_name
```

Verify that the bucket is private, encryption is enabled, and versioning is enabled. When enabling versioning for the first time, AWS recommends allowing 15 minutes before writing objects to the bucket. Continue with the explanation and IAM review during this interval.

> **Production warning:** Keep `force_destroy = false` for production state buckets. Consider additional deletion protection, separate administration and recovery procedures. `force_destroy = true` here exists only to clean up the disposable training bucket, including its object versions.

### Step 2 – Check backend access permissions

The identity running Terraform needs the following S3 permissions for its state backend, in addition to permissions for the infrastructure managed by Terraform. The bootstrap identity also needs permissions to create, configure and delete the lab bucket.

| Resource | Required actions for this default-workspace example |
| --- | --- |
| `arn:aws:s3:::YOUR-BUCKET` | `s3:ListBucket` (scope to the state prefix as appropriate) |
| `arn:aws:s3:::YOUR-BUCKET/dev/terraform.tfstate` | `s3:GetObject`, `s3:PutObject` |
| `arn:aws:s3:::YOUR-BUCKET/dev/terraform.tfstate.tflock` | `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject` |

Replace `YOUR-BUCKET` with your actual name. Ask the lab administrator to grant scoped permissions if necessary. Do not use a broad full-access policy solely for state locking. This list covers the default workspace with SSE-S3, not all possible workspace or KMS configurations.

### Step 3 – Migrate local state to S3

Return to the original project:

```bash
cd ../terraform-aws
terraform state list
```

Inside the existing `terraform` block in `main.tf`, add the following backend block. Do not remove the provider settings or create a second `terraform` block unnecessarily. Replace the example bucket name with the exact output from Step 1.

```go
backend "s3" {
  bucket       = "tf-remote-s3-techpro-123456789012-alex"
  key          = "dev/terraform.tfstate"
  region       = "us-east-1"
  encrypt      = true
  use_lockfile = true
}
```

- `bucket`: the pre-created S3 bucket that stores state.
- `key`: the object path for the state file.
- `region`: the Region of the backend bucket.
- `encrypt`: enables server-side encryption of state and lock objects.
- `use_lockfile`: enables S3-native state locking.

A backend block cannot refer to Terraform variables, locals or resource outputs directly. Copy the actual bucket name into it.
```bash
terraform apply -auto-approve  

terraform init  

terraform apply -auto-approve
```

Migrate the existing local state:

```bash
terraform init -migrate-state
terraform state list
terraform plan
```

When prompted to copy the existing state to S3, verify the destination and enter `yes`. The plan should show no infrastructure changes if you have changed only the backend. If it proposes unexpected creation or deletion, stop and inspect the migration before applying anything.

In the AWS console, open your S3 bucket and locate `dev/terraform.tfstate`. Confirm that the EC2 instance is still tracked by Terraform. Do not download or share the contents of the state file unnecessarily.

### Step 4 – Demonstrate S3 versioning

Append this resource to `terraform-aws/main.tf` :

```go
resource "aws_s3_bucket" "tf-test-1" {
  bucket = "techpro-test-versioning-"
}
```

```bash
terraform plan
terraform apply
```

In the state bucket, enable **Show versions** in the S3 console. Inspect the versions of `dev/terraform.tfstate`. A successful state-changing operation normally creates another version. Versioning provides a recovery mechanism; it does not prevent concurrent changes.

### Step 5 – Demonstrate state locking

Append another resource to the same `main.tf`:

```go
resource "aws_s3_bucket" "tf-test-2" {
  bucket = "techpro-test-2-locking-2"
}
```

Open two terminals in the same `terraform-aws` directory, using the same backend and default workspace.

**Terminal 1:**

```bash
terraform apply
```

Leave the apply waiting at its confirmation prompt. While the first operation holds the lock, refresh the S3 console to look for `dev/terraform.tfstate.tflock` (it is temporary).

**Terminal 2:**

```bash
terraform plan -lock-timeout=5s
```

The second operation should fail to acquire the state lock if Terminal 1 still holds it. If it succeeds, the first operation may already have released the lock; repeat the demonstration without approving Terminal 1 until the second command completes.

Return to Terminal 1 and approve the changes if the plan is correct. After it completes, the current `.tflock` object should no longer be present (its previous versions may remain because versioning is enabled).

**Terminal 2:**

```bash
terraform plan
```

This time the operation should succeed. Do not bypass locking with `-lock=false` or manually delete an active lock. `terraform force-unlock` is for verified stale locks only, never an active operation.

### Step 6 – Clean up Parts 1 and 2

Destroy the managed infrastructure while the S3 backend still exists:

```bash
# Run from terraform-aws
terraform destroy
terraform state list
```

Review and approve the destroy plan. Confirm the state no longer contains managed lab resources. Keep the backend until the destroy succeeds. The AMI created manually in Part 1 is not managed by Terraform.

Next, remove the `backend "s3"` block from `terraform-aws/main.tf` and migrate the remaining state back to local storage while the remote bucket is still available:

```bash
terraform init -migrate-state
```

Confirm the migration when prompted. Then destroy the dedicated backend bucket from its bootstrap project:

```bash
cd ../s3-backend
terraform destroy
```

Review and approve the destroy plan. This deletes the disposable bucket and all its stored versions because `force_destroy` is enabled. Never use these cleanup steps on shared or production state buckets.

Finally, in the EC2 console, deregister the `my-ami` image created for this lab and delete its associated lab EBS snapshots if they are not needed by any other AMI or resource. If you created a separate source EC2 instance only for this lab, terminate it and check for leftover volumes. Do not delete shared course infrastructure or the Terraform runner.

## Part 3 – Terraform Provisioners

Reference: [Terraform Provisioners](https://developer.hashicorp.com/terraform/language/provisioners)

Provisioners run specific actions during a resource's lifecycle, commonly after creation. Terraform cannot reliably model all the operating-system changes made by scripts. Use provisioners as a last resort; prefer EC2 User Data (cloud-init), Packer-built images, Ansible or AWS Systems Manager for production configuration when appropriate.

| Provisioner | Where it runs / what it does |
| --- | --- |
| `local-exec` | Executes a command on the machine running Terraform. |
| `remote-exec` | Runs commands on a remote resource over SSH or WinRM. |
| `file` | Copies files, directories or content to the remote resource over SSH or WinRM. |

A `connection` block tells Terraform how to connect to the remote resource. The `self` object refers to the parent resource and exposes its attributes, such as `self.public_ip`.

### Step 1 – Prepare SSH access

- Go to your local machine and run the following command. 

```bash
scp -i ~/.ssh/<your pem file> <your pem file> ubuntu@<terraform instance public ip>:/home/ubuntu
```

### Step 2 – Create the provisioner project

```bash
mkdir -p Provisioners
cd Provisioners
touch main.tf
```

Add the following to `Provisioners/main.tf`:

```go
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.26.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}

resource "aws_instance" "instance" {
  ami = "ami-068c0051b15cdb816"
  instance_type = "t3.micro"
  key_name = "techpro"
  vpc_security_group_ids = [aws_security_group.tf-sec-gr.id]
  tags = {
    Name = "terraform-instance-with-provisioner"
  }

  provisioner "local-exec" {
    command = "echo http://${self.public_ip} > public_ip.txt"     
  }

  connection {
    host = self.public_ip
    type = "ssh"
    user = "ec2-user"
    private_key = file(pathexpand("~/.ssh/linux.pem"))     # key.pem 
  }
 
  provisioner "remote-exec" {
    inline = [
      "sudo dnf -y install nginx",
      "sudo systemctl enable nginx",
      "sudo systemctl start nginx"
    ]
  }

  provisioner "file" {
    content = self.public_ip
    destination = "/home/ec2-user/my_public_ip.txt"
  }

}

resource "aws_security_group" "tf-sec-gr" {
  name = "tf-provisioner-sg"
  tags = {
    Name = "tf-provisioner-sg"
  }

  ingress {
    from_port   = 80
    protocol    = "tcp"
    to_port     = 80
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
      from_port = 22
      protocol = "tcp"
      to_port = 22
      cidr_blocks = [ "0.0.0.0/0" ]
  }

  egress {
      from_port = 0
      protocol = -1
      to_port = 0
      cidr_blocks = [ "0.0.0.0/0" ]
  }
}
```

### Step 3 – Initialize, deploy and verify

```bash
terraform init
terraform fmt
terraform validate
terraform plan
terraform apply
```

Check the `local-exec` result on the Terraform runner:

```bash
ls -l public_ip.txt
cat public_ip.txt
```

Check Nginx over HTTP:

```bash
curl -I "$(cat public_ip.txt)"
```

### Step 4 – Clean up Part 3

From the `Provisioners` directory:

```bash
terraform destroy
terraform state list
rm -f public_ip.txt
```

Review and approve the destroy plan. Confirm the lab EC2 instance and security group have been removed. `public_ip.txt` was created by a local shell command, so Terraform does not manage or automatically delete it.

If you imported a temporary EC2 key pair specifically for this lab, remove that key pair and its local private/public key files after confirming that no other instance needs them. Do not delete a shared key pair or the Terraform runner. Check the AWS console for any remaining lab resources.

## Final Review

- A **resource** creates or manages infrastructure; a **data source** retrieves existing information.
- A remote S3 backend centralizes state; versioning helps recovery and `use_lockfile = true` prevents simultaneous state writes.
- Provisioners demonstrate local and remote operations, but purpose-built configuration tools are preferable in production.

## Additional References

- [Terraform init and state migration](https://developer.hashicorp.com/terraform/cli/commands/init)
- [Amazon Linux 2023 AMI public parameters](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/finding-an-ami-parameter-store.html)
- [EC2 security group rules](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-rules-reference.html)
- [S3 Versioning](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html)
