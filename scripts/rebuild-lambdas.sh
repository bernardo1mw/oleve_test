#!/bin/bash

set -e

echo "🔧 Rebuilding Lambda functions with dependencies..."

# Function to build lambda with dependencies
build_lambda() {
    local lambda_name=$1
    local lambda_dir=$2
    
    echo "📦 Building $lambda_name..."
    
    cd "$lambda_dir"
    
    # Create a temporary directory for building
    mkdir -p /tmp/lambda-build
    rm -rf /tmp/lambda-build/*
    
    # Copy source files
    cp lambda_function.py /tmp/lambda-build/
    cp requirements.txt /tmp/lambda-build/
    
    # Install dependencies
    cd /tmp/lambda-build
    
    # Special handling for validation lambda (PyTorch)
    if [ "$lambda_name" = "oleve-validation" ]; then
        echo "🔧 Installing minimal PyTorch for validation lambda..."
        # Install only essential packages with minimal dependencies
        pip install torch --index-url https://download.pytorch.org/whl/cpu -t . --no-deps --no-cache-dir
        pip install transformers --no-deps --no-cache-dir -t .
        pip install pillow --no-deps --no-cache-dir -t .
        pip install numpy --no-deps --no-cache-dir -t .
        pip install boto3 structlog aiohttp --no-cache-dir -t .
    else
        pip install -r requirements.txt -t .
    fi
    
    # Create deployment package (exclude large unnecessary files)
    zip -r "${lambda_name}.zip" . \
        -x "*.pyc" \
        -x "__pycache__/*" \
        -x "*/tests/*" \
        -x "*/test_*" \
        -x "*/__pycache__/*" \
        -x "*/docs/*" \
        -x "*/examples/*" \
        -x "*/data/*" \
        -x "*/bin/*" \
        -x "*/platform/*" \
        -x "*.dist-info/*" \
        -x "*/LICENSE*" \
        -x "*/README*" \
        -x "*/METADATA" \
        -x "*/RECORD" \
        -x "*/WHEEL" \
        -x "*/INSTALLER" \
        -x "torch/lib/*" \
        -x "torch/share/*" \
        -x "torch/include/*" \
        -x "torch/bin/*" \
        -x "torchvision/datasets/*" \
        -x "torchvision/models/*" \
        -x "torchvision/transforms/*" \
        -x "transformers/tests/*" \
        -x "transformers/docs/*" \
        -x "transformers/examples/*" \
        -x "numpy/tests/*" \
        -x "numpy/doc/*" \
        -x "numpy/distutils/*" \
        -x "numpy/f2py/*" \
        -x "numpy/typing/*" \
        -x "numpy/compat/*" \
        -x "numpy/char/*" \
        -x "numpy/rec/*" \
        -x "numpy/core/*" \
        -x "numpy/linalg/*" \
        -x "numpy/fft/*" \
        -x "numpy/polynomial/*" \
        -x "numpy/random/*" \
        -x "numpy/lib/*" \
        -x "numpy/ma/*" \
        -x "numpy/matrixlib/*" \
        -x "numpy/_typing/*" \
        -x "numpy/_utils/*" \
        -x "numpy/_pyinstaller/*" \
        -x "numpy/_pytesttester.py" \
        -x "numpy/conftest.py" \
        -x "numpy/version.py" \
        -x "numpy/_array_api_info.py" \
        -x "numpy/_globals.py" \
        -x "numpy/_expired_attrs_2_0.py" \
        -x "numpy/__config__.py" \
        -x "numpy/dtypes.py" \
        -x "numpy/ctypeslib.py" \
        -x "numpy/matlib.py" \
        -x "numpy/exceptions.py" \
        -x "numpy/_distributor_init.py" \
        -x "numpy/__init__.pxd" \
        -x "numpy/__init__.cython-30.pxd" \
        -x "numpy/py.typed" \
        -x "numpy/_core/lib/*" \
        -x "numpy/_core/include/*" \
        -x "numpy/_core/*.so" \
        -x "numpy.libs/*" \
        -x "pillow.libs/*" \
        -x "torchvision.libs/*" \
        -x "functorch/*" \
        -x "torchgen/*" \
        -x "bin/*"
    
    # Deploy to LocalStack - try update first, then create if it fails
    if aws --endpoint-url=http://localhost:4566 lambda update-function-code \
        --function-name "$lambda_name" \
        --zip-file "fileb://${lambda_name}.zip" \
        --region us-east-1 2>/dev/null; then
        echo "✅ Updated existing function $lambda_name"
    else
        echo "📝 Creating new function $lambda_name..."
        aws --endpoint-url=http://localhost:4566 lambda create-function \
            --function-name "$lambda_name" \
            --runtime python3.9 \
            --role arn:aws:iam::000000000000:role/lambda-role \
            --handler lambda_function.lambda_handler \
            --zip-file "fileb://${lambda_name}.zip" \
            --region us-east-1
        echo "✅ Created new function $lambda_name"
    fi
    
    echo "✅ $lambda_name deployed successfully"
    
    # Cleanup
    rm -rf /tmp/lambda-build
}

# Build all lambdas
build_lambda "oleve-warmup" "/home/bernardo/Desktop/testes/oleve/aws/lambda/warmup"
build_lambda "oleve-scraping" "/home/bernardo/Desktop/testes/oleve/aws/lambda/scraping" 
build_lambda "oleve-validation" "/home/bernardo/Desktop/testes/oleve/aws/lambda/validation"

echo "🎉 All Lambda functions rebuilt successfully!"

# Test one lambda
echo "🧪 Testing oleve-scraping..."
echo '{"prompt_id": "test", "prompt_text": "test"}' | base64 -w 0 > /tmp/test-payload.b64
aws --endpoint-url=http://localhost:4566 lambda invoke \
    --function-name oleve-scraping \
    --payload fileb:///tmp/test-payload.b64 \
    --region us-east-1 /tmp/test-response.json

echo "Response:"
cat /tmp/test-response.json
