# Données éphémères : table des tâches et bucket des fichiers. Œuvres protégées : on ne garde rien.

# À la demande : la capacité provisionnée gratuite (25 RCU/WCU par région) est déjà prise par flair.
resource "aws_dynamodb_table" "main" {
  name                        = "piano2score"
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "pk"
  range_key                   = "sk"
  deletion_protection_enabled = true

  attribute {
    name = "pk"
    type = "S"
  }
  attribute {
    name = "sk"
    type = "S"
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }
  # Pas de PITR : tâches et liens de 48 h au plus, rien à restaurer.
}

# uploads/<uid>/<id>/source : supprimé par le worker dès la fin, sinon par le cycle de vie (1 jour).
# results/<uid>/<id>/* : PDF, MusicXML, MIDI, aperçu ; supprimés au bout de 2 jours (minuit UTC suivant
# l'échéance, soit 48-72 h) ou à la demande (DELETE /api/jobs/<id>). Pas de versionnement : effacer efface.
resource "aws_s3_bucket" "data" {
  bucket = "piano2score-data-${local.account}"
}

resource "aws_s3_bucket_public_access_block" "data" {
  bucket                  = aws_s3_bucket.data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "data" {
  bucket = aws_s3_bucket.data.id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_policy" "data" {
  bucket = aws_s3_bucket.data.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "TLSOnly"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.data.arn, "${aws_s3_bucket.data.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
  depends_on = [aws_s3_bucket_public_access_block.data]
}

resource "aws_s3_bucket_lifecycle_configuration" "data" {
  bucket = aws_s3_bucket.data.id
  rule {
    id     = "uploads-1d"
    status = "Enabled"
    filter {
      prefix = "uploads/"
    }
    expiration {
      days = 1
    }
  }
  rule {
    id     = "results-2d"
    status = "Enabled"
    filter {
      prefix = "results/"
    }
    expiration {
      days = 2
    }
  }
  rule {
    id     = "abort-multipart-1d"
    status = "Enabled"
    filter {}
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

# Le navigateur dépose le fichier directement (POST présigné) et lit l'aperçu (GET présigné).
resource "aws_s3_bucket_cors_configuration" "data" {
  bucket = aws_s3_bucket.data.id
  cors_rule {
    allowed_methods = ["POST", "GET"]
    allowed_origins = [local.public_url]
    allowed_headers = ["*"]
    max_age_seconds = 3600
  }
}

locals {
  # Hôte « virtual host » des URL présignées (api/storage.py) : autorisé par la CSP.
  data_host = "${aws_s3_bucket.data.id}.s3.eu-north-1.amazonaws.com"
}
