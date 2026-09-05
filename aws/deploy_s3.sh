#!/bin/bash
# AWS S3 & CloudFront Frontend Deployment Script

S3_BUCKET_NAME="neervibe-storefront-assets"
DISTRIBUTION_ID="YOUR_CLOUDFRONT_DISTRIBUTION_ID"

echo "=== Uploading static files to AWS S3 ==="
aws s3 sync ./static s3://$S3_BUCKET_NAME/ --delete --acl public-read

echo "=== Invalidating CloudFront Cache ==="
if [ "$DISTRIBUTION_ID" != "YOUR_CLOUDFRONT_DISTRIBUTION_ID" ]; then
  aws cloudfront create-invalidation --distribution-id $DISTRIBUTION_ID --paths "/*"
fi

echo "S3 deployment completed."
