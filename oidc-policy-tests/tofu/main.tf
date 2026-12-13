terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.0.0"
    }
  }
}

resource "aws_iam_role" "example" {
  for_each = toset(["github", "gitlab"])

  name               = "offline-${each.key}-release-example"
  assume_role_policy = jsonencode(jsondecode(file("${path.module}/../${each.key}-trust.json")))
}
