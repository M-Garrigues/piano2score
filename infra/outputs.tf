output "url" {
  value = local.public_url
}

output "distribution_id" {
  value = aws_cloudfront_distribution.main.id
}

output "site_bucket" {
  value = aws_s3_bucket.site.id
}

output "worker_repository" {
  value = aws_ecr_repository.worker.repository_url
}

output "worker_function" {
  value = aws_lambda_function.worker.function_name
}
