# Lambda piano2score-api : HTTP (Function URL derrière CloudFront, OAC), zip construit par Tofu depuis
# api/ (stdlib + boto3 du runtime), comme flair-api.

locals {
  api_name    = "piano2score-api"
  worker_name = "piano2score-worker"
}

data "archive_file" "api" {
  type        = "zip"
  source_dir  = "${path.module}/../api"
  output_path = "${path.module}/.build/api.zip"
  excludes    = ["__pycache__", "**/__pycache__/**", "**/*.pyc"]
}

resource "aws_iam_role" "api" {
  name = local.api_name
  # limite imposée par infra/bootstrap : le rôle de la CI ne crée que des rôles bornés
  permissions_boundary = "arn:aws:iam::${local.account}:policy/piano2score-boundary"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "lambda.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy" "api" {
  name = local.api_name
  role = aws_iam_role.api.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.api.arn}:*"
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:DeleteItem", "dynamodb:Query"]
        Resource = aws_dynamodb_table.main.arn
      },
      {
        # PutObject : signature des POST présignés (dépôt) ; GetObject : HEAD du dépôt et liens de résultats.
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:GetObject", "s3:DeleteObject"]
        Resource = ["${aws_s3_bucket.data.arn}/uploads/*", "${aws_s3_bucket.data.arn}/results/*"]
      },
      {
        Effect    = "Allow"
        Action    = "s3:ListBucket"
        Resource  = aws_s3_bucket.data.arn
        Condition = { StringLike = { "s3:prefix" = ["results/*"] } }
      },
      {
        Effect   = "Allow"
        Action   = "lambda:InvokeFunction"
        Resource = aws_lambda_function.worker.arn
      },
      ], local.email_mode ? [{
        Effect   = "Allow"
        Action   = ["ses:SendEmail", "ses:SendRawEmail"]
        Resource = [aws_sesv2_email_identity.main[0].arn, aws_sesv2_configuration_set.main[0].arn]
    }] : [])
  })
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${local.api_name}"
  retention_in_days = 14
}

# Clé HMAC des sessions, gardée dans l'état chiffré. Rotation (déconnecte tout le monde) :
# tofu apply -replace=random_password.session
resource "random_password" "session" {
  length  = 64
  special = false
}

resource "aws_lambda_function" "api" {
  function_name    = local.api_name
  role             = aws_iam_role.api.arn
  architectures    = ["arm64"]
  runtime          = "python3.13"
  handler          = "handler.lambda_handler"
  filename         = data.archive_file.api.output_path
  source_code_hash = data.archive_file.api.output_base64sha256
  memory_size      = 256
  timeout          = 15
  # Plafond : la concurrence du compte est partagée avec Optrail et flair (docs/deploiement.md §6).
  reserved_concurrent_executions = 2

  environment {
    variables = merge({
      AUTH_MODE        = var.auth_mode
      PUBLIC_URL       = local.public_url
      TABLE            = aws_dynamodb_table.main.name
      DATA_BUCKET      = aws_s3_bucket.data.id
      SESSION_SECRET   = random_password.session.result
      TURNSTILE_SECRET = var.turnstile_secret
      WORKER_FUNCTION  = aws_lambda_function.worker.function_name
      WORKER_TIMEOUT   = tostring(aws_lambda_function.worker.timeout)
      MAX_SECONDS      = tostring(var.max_seconds)
      MAX_BYTES        = tostring(300 * 1024 * 1024)
      JOBS_PER_DAY     = tostring(var.jobs_per_day)
      JOBS_PER_DAY_IP  = tostring(var.jobs_per_day_ip)
      JOBS_PER_DAY_ALL = tostring(var.jobs_per_day_all)
      RESULT_HOURS     = "48"
      }, local.email_mode ? {
      ALLOWED_EMAILS        = var.allowed_emails
      MAIL_FROM             = "noreply@${var.domain}"
      SES_CONFIGURATION_SET = aws_sesv2_configuration_set.main[0].configuration_set_name
    } : {})
  }

  logging_config {
    log_format = "Text"
    log_group  = aws_cloudwatch_log_group.api.name
  }

  depends_on = [aws_iam_role_policy.api]
}

resource "aws_lambda_function_url" "api" {
  function_name      = aws_lambda_function.api.function_name
  authorization_type = "AWS_IAM" # seul CloudFront (OAC) peut l'appeler
  invoke_mode        = "BUFFERED"
}

# Les Function URL exigent les deux permissions (InvokeFunctionUrl et InvokeFunction).
resource "aws_lambda_permission" "cloudfront_url" {
  statement_id           = "cloudfront-url"
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = aws_lambda_function.api.function_name
  principal              = "cloudfront.amazonaws.com"
  source_arn             = aws_cloudfront_distribution.main.arn
  function_url_auth_type = "AWS_IAM"
}

resource "aws_lambda_permission" "cloudfront_invoke" {
  statement_id             = "cloudfront-invoke"
  action                   = "lambda:InvokeFunction"
  function_name            = aws_lambda_function.api.function_name
  principal                = "cloudfront.amazonaws.com"
  source_arn               = aws_cloudfront_distribution.main.arn
  invoked_via_function_url = true
}
