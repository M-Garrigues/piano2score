# piano2score, infrastructure de production (docs/deploiement.md). Appliquée par scripts/deploy.sh.
# Même compte et même région que flair et Optrail (698766075762, eu-north-1) ; état dans le bucket
# d'Optrail sous une clé distincte ; toutes les ressources sont préfixées piano2score-.

terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.0"
    }
  }
  backend "s3" {
    bucket       = "optrail-tfstate-698766075762"
    key          = "piano2score/prod.tfstate"
    region       = "eu-north-1"
    encrypt      = true
    use_lockfile = true
  }
}

provider "aws" {
  region              = "eu-north-1"
  allowed_account_ids = ["698766075762"] # jamais un autre compte (compte perso Optrail)
  default_tags {
    tags = { project = "piano2score", managed_by = "opentofu" }
  }
}

# ACM pour CloudFront : us-east-1 obligatoirement.
provider "aws" {
  alias               = "us_east_1"
  region              = "us-east-1"
  allowed_account_ids = ["698766075762"]
  default_tags {
    tags = { project = "piano2score", managed_by = "opentofu" }
  }
}

provider "cloudflare" {
  api_token = var.cloudflare_api_token
}

data "aws_caller_identity" "me" {}

locals {
  account    = data.aws_caller_identity.me.account_id
  public_url = "https://${var.domain}"
}
