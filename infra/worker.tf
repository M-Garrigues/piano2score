# Lambda piano2score-worker : image conteneur arm64 (ECR), poussée par scripts/deploy.sh.
# Invoquée en asynchrone par l'API, jamais relancée ; 2 tâches en parallèle au plus.

resource "aws_ecr_repository" "worker" {
  name                 = local.worker_name
  image_tag_mutability = "IMMUTABLE" # étiquette = empreinte du contexte de build (deploy.sh)
  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "worker" {
  repository = aws_ecr_repository.worker.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "3 dernières images (retour arrière possible), ≈ 0,1 $/Go/mois"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 3 }
      action       = { type = "expire" }
    }]
  })
}

resource "aws_iam_role" "worker" {
  name = local.worker_name
  # limite imposée par infra/bootstrap : le rôle de la CI ne crée que des rôles bornés
  permissions_boundary = "arn:aws:iam::${local.account}:policy/piano2score-boundary"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "lambda.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy" "worker" {
  name = local.worker_name
  role = aws_iam_role.worker.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.worker.arn}:*"
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:UpdateItem"]
        Resource = aws_dynamodb_table.main.arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:DeleteObject"]
        Resource = "${aws_s3_bucket.data.arn}/uploads/*"
      },
      {
        Effect   = "Allow"
        Action   = "s3:PutObject"
        Resource = "${aws_s3_bucket.data.arn}/results/*"
      },
    ]
  })
}

resource "aws_cloudwatch_log_group" "worker" {
  name              = "/aws/lambda/${local.worker_name}"
  retention_in_days = 14
}

resource "aws_lambda_function" "worker" {
  function_name = local.worker_name
  role          = aws_iam_role.worker.arn
  package_type  = "Image"
  image_uri     = var.worker_image
  architectures = ["arm64"]
  memory_size   = var.worker_memory_mb
  timeout       = 900 # maximum Lambda ; la durée audio est bornée en conséquence (var.max_seconds)
  ephemeral_storage {
    size = 3072 # fichier déposé (≤ 300 Mo), WAV extrait (≈ 5 Mo/min), sorties
  }
  # 2 tâches simultanées au plus : protège la concurrence du compte partagé et la facture.
  # Au-delà, Lambda garde les invocations asynchrones en file (jusqu'à maximum_event_age_in_seconds).
  reserved_concurrent_executions = 2

  environment {
    variables = {
      TABLE       = aws_dynamodb_table.main.name
      DATA_BUCKET = aws_s3_bucket.data.id
      MAX_SECONDS = tostring(var.max_seconds)
      P2S_THREADS = tostring(max(1, floor(var.worker_memory_mb / 1769 + 0.5)))
      # DuET ONNX sans pré-empaquetage des poids : ≈ 150 Mo de moins, décodeur ≈ 12 % plus lent
      P2S_DUET_ORT_PREPACK = var.worker_memory_mb < 4096 ? "0" : "1"
    }
  }

  logging_config {
    log_format = "Text"
    log_group  = aws_cloudwatch_log_group.worker.name
  }

  depends_on = [aws_iam_role_policy.worker]
}

resource "aws_lambda_function_event_invoke_config" "worker" {
  function_name                = aws_lambda_function.worker.function_name
  maximum_retry_attempts       = 0     # un échec est écrit dans la tâche ; jamais de double calcul
  maximum_event_age_in_seconds = 10800 # 3 h en file au plus (api/routes.py QUEUE_MAX)
}
