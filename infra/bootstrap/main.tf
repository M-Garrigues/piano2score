# Amorce du déploiement par GitHub Actions (docs/deploiement.md §11). Appliquée UNIQUEMENT depuis le
# poste du fondateur par scripts/deploy.sh (session admin), jamais par la CI : le rôle de la CI ne peut
# modifier ni lui-même ni la limite de permissions qu'il impose aux rôles qu'il crée.
#
# - fournisseur OIDC GitHub (unique par compte : créé ici seulement s'il n'existe pas déjà) ;
# - limite de permissions piano2score-boundary, obligatoire sur tout rôle créé par la CI ;
# - rôle gha-piano2score-deploy, endossable seulement par ce dépôt, branche main.

terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
  backend "s3" {
    bucket       = "optrail-tfstate-698766075762"
    key          = "piano2score/bootstrap.tfstate"
    region       = "eu-north-1"
    encrypt      = true
    use_lockfile = true
  }
}

provider "aws" {
  region              = "eu-north-1"
  allowed_account_ids = ["698766075762"]
  default_tags {
    tags = { project = "piano2score", managed_by = "opentofu" }
  }
}

variable "github_repo" {
  type        = string
  description = "owner/nom du dépôt autorisé à déployer"
}

variable "create_oidc_provider" {
  type        = bool
  description = "false si le fournisseur OIDC GitHub existe déjà dans le compte (créé par un autre projet)"
}

data "aws_caller_identity" "me" {}

locals {
  account  = data.aws_caller_identity.me.account_id
  oidc_url = "token.actions.githubusercontent.com"
  oidc_arn = "arn:aws:iam::${local.account}:oidc-provider/${local.oidc_url}"
  boundary = "arn:aws:iam::${local.account}:policy/piano2score-boundary"
  roles    = "arn:aws:iam::${local.account}:role/piano2score-*"
}

resource "aws_iam_openid_connect_provider" "github" {
  count          = var.create_oidc_provider ? 1 : 0
  url            = "https://${local.oidc_url}"
  client_id_list = ["sts.amazonaws.com"]
}

# Plafond des rôles Lambda : sur-ensemble de ce dont l'API et le worker ont besoin, rien d'autre.
resource "aws_iam_policy" "boundary" {
  name = "piano2score-boundary"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:eu-north-1:${local.account}:log-group:/aws/lambda/piano2score-*"
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:DeleteItem", "dynamodb:Query"]
        Resource = "arn:aws:dynamodb:eu-north-1:${local.account}:table/piano2score"
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:ListBucket"]
        Resource = ["arn:aws:s3:::piano2score-data-${local.account}", "arn:aws:s3:::piano2score-data-${local.account}/*"]
      },
      {
        Effect   = "Allow"
        Action   = "lambda:InvokeFunction"
        Resource = "arn:aws:lambda:eu-north-1:${local.account}:function:piano2score-*"
      },
      {
        Effect   = "Allow"
        Action   = ["ses:SendEmail", "ses:SendRawEmail"]
        Resource = "*"
      },
    ]
  })
}

resource "aws_iam_role" "deploy" {
  name                 = "gha-piano2score-deploy"
  max_session_duration = 7200 # build de l'image + création CloudFront
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRoleWithWebIdentity"
      Principal = { Federated = local.oidc_arn }
      Condition = {
        StringEquals = {
          "${local.oidc_url}:aud" = "sts.amazonaws.com"
          "${local.oidc_url}:sub" = "repo:${var.github_repo}:ref:refs/heads/main"
        }
      }
    }]
  })
  depends_on = [aws_iam_openid_connect_provider.github]
}

# Tout ce que tofu et deploy.sh font sur les ressources piano2score-*, et rien hors de ce périmètre,
# sauf CloudFront et ACM (pas de restriction par ressource possible à la création).
resource "aws_iam_role_policy" "deploy" {
  name = "deploy"
  role = aws_iam_role.deploy.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "State"
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
        Resource = "arn:aws:s3:::optrail-tfstate-${local.account}/piano2score/prod.tfstate*"
      },
      {
        Sid      = "StateList"
        Effect   = "Allow"
        Action   = "s3:ListBucket"
        Resource = "arn:aws:s3:::optrail-tfstate-${local.account}"
      },
      {
        Sid      = "Buckets"
        Effect   = "Allow"
        Action   = "s3:*"
        Resource = ["arn:aws:s3:::piano2score-*", "arn:aws:s3:::piano2score-*/*"]
      },
      {
        Sid      = "Table"
        Effect   = "Allow"
        Action   = "dynamodb:*"
        Resource = "arn:aws:dynamodb:eu-north-1:${local.account}:table/piano2score"
      },
      {
        Sid      = "Functions"
        Effect   = "Allow"
        Action   = "lambda:*"
        Resource = "arn:aws:lambda:eu-north-1:${local.account}:function:piano2score-*"
      },
      {
        Sid      = "LambdaRead"
        Effect   = "Allow"
        Action   = ["lambda:GetAccountSettings", "lambda:ListFunctions"]
        Resource = "*"
      },
      {
        Sid      = "Registry"
        Effect   = "Allow"
        Action   = "ecr:*"
        Resource = "arn:aws:ecr:eu-north-1:${local.account}:repository/piano2score-worker"
      },
      {
        Sid      = "RegistryLogin"
        Effect   = "Allow"
        Action   = "ecr:GetAuthorizationToken"
        Resource = "*"
      },
      {
        Sid      = "Logs"
        Effect   = "Allow"
        Action   = "logs:*"
        Resource = ["arn:aws:logs:eu-north-1:${local.account}:log-group:/aws/lambda/piano2score-*"]
      },
      {
        Sid      = "LogsRead"
        Effect   = "Allow"
        Action   = ["logs:DescribeLogGroups", "logs:DescribeMetricFilters"]
        Resource = "*"
      },
      {
        Sid      = "Alarms"
        Effect   = "Allow"
        Action   = ["cloudwatch:PutMetricAlarm", "cloudwatch:DeleteAlarms", "cloudwatch:TagResource", "cloudwatch:UntagResource", "cloudwatch:ListTagsForResource"]
        Resource = "arn:aws:cloudwatch:eu-north-1:${local.account}:alarm:piano2score-*"
      },
      {
        Sid      = "AlarmsRead"
        Effect   = "Allow"
        Action   = "cloudwatch:DescribeAlarms"
        Resource = "*"
      },
      {
        Sid      = "Topic"
        Effect   = "Allow"
        Action   = "sns:*"
        Resource = "arn:aws:sns:eu-north-1:${local.account}:piano2score-*"
      },
      {
        Sid      = "Mail"
        Effect   = "Allow"
        Action   = "ses:*"
        Resource = ["arn:aws:ses:eu-north-1:${local.account}:identity/piano2score.*", "arn:aws:ses:eu-north-1:${local.account}:configuration-set/piano2score"]
      },
      {
        Sid      = "Cdn"
        Effect   = "Allow"
        Action   = ["cloudfront:*", "acm:*"]
        Resource = "*"
      },
      {
        Sid      = "IamRead"
        Effect   = "Allow"
        Action   = ["iam:GetRole", "iam:GetRolePolicy", "iam:ListRolePolicies", "iam:ListAttachedRolePolicies", "iam:ListInstanceProfilesForRole", "iam:GetPolicy", "iam:GetPolicyVersion"]
        Resource = "*"
      },
      {
        Sid       = "RolesWithBoundary"
        Effect    = "Allow"
        Action    = ["iam:CreateRole", "iam:PutRolePolicy"]
        Resource  = local.roles
        Condition = { StringEquals = { "iam:PermissionsBoundary" = local.boundary } }
      },
      {
        Sid      = "Roles"
        Effect   = "Allow"
        Action   = ["iam:DeleteRole", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole", "iam:UpdateRole", "iam:UpdateRoleDescription", "iam:UpdateAssumeRolePolicy"]
        Resource = local.roles
      },
      {
        Sid       = "PassRoles"
        Effect    = "Allow"
        Action    = "iam:PassRole"
        Resource  = local.roles
        Condition = { StringEquals = { "iam:PassedToService" = "lambda.amazonaws.com" } }
      },
      {
        Sid      = "NoBoundaryEscape"
        Effect   = "Deny"
        Action   = ["iam:DeleteRolePermissionsBoundary", "iam:PutRolePermissionsBoundary", "iam:AttachRolePolicy", "iam:CreatePolicyVersion", "iam:SetDefaultPolicyVersion", "iam:DeletePolicy"]
        Resource = "*"
      },
    ]
  })
}

output "deploy_role_arn" {
  value = aws_iam_role.deploy.arn
}
