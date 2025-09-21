# AWS Cleanup Tool - Advanced Filtering Guide

## 🎯 **Overview**

The AWS Cleanup Tool now includes a comprehensive filtering system that allows you to precisely select which resources to clean up based on various criteria. This prevents accidental deletion of important resources and gives you fine-grained control over the cleanup process.

## 🔧 **Filter Types**

### 1. **Tag-Based Filtering**

Filter resources based on their AWS tags.

#### **Include Tags**
```bash
# Include resources with specific tag key-value pairs
python aws-cleanup.py ec2 full --include-tags Environment=production Project=myproject

# Include resources with any tag containing "backup"
python aws-cleanup.py s3 full --include-tags backup

# Include resources with specific tag keys
python aws-cleanup.py ec2 full --include-tags Owner Environment
```

#### **Exclude Tags**
```bash
# Exclude resources with specific tag key-value pairs
python aws-cleanup.py ec2 full --exclude-tags Environment=development Protected=true

# Exclude resources with any tag containing "test"
python aws-cleanup.py ec2 full --exclude-tags test

# Exclude resources with specific tag keys
python aws-cleanup.py ec2 full --exclude-tags Backup Critical
```

### 2. **Name-Based Filtering**

Filter resources based on their names using wildcards and regex patterns.

#### **Include Names**
```bash
# Include resources with names starting with "prod-"
python aws-cleanup.py ec2 full --include-names "prod-*"

# Include resources with names matching multiple patterns
python aws-cleanup.py ec2 full --include-names "prod-*" "myapp-*" "production-*"

# Use regex patterns (must start with ^ or contain .*)
python aws-cleanup.py ec2 full --include-names "^production-.*" ".*-backup"
```

#### **Exclude Names**
```bash
# Exclude resources with names starting with "test-"
python aws-cleanup.py ec2 full --exclude-names "test-*"

# Exclude resources with names ending with "-backup"
python aws-cleanup.py s3 full --exclude-names "*-backup"

# Exclude resources with names containing "temp"
python aws-cleanup.py ec2 full --exclude-names "*temp*"
```

### 3. **Age-Based Filtering**

Filter resources based on their creation/launch time.

#### **Minimum Age**
```bash
# Only include resources older than 7 days
python aws-cleanup.py ec2 full --min-age-days 7

# Only include resources older than 30 days
python aws-cleanup.py rds full --min-age-days 30
```

#### **Maximum Age**
```bash
# Only include resources newer than 365 days
python aws-cleanup.py ec2 full --max-age-days 365

# Only include resources between 7 and 30 days old
python aws-cleanup.py ec2 full --min-age-days 7 --max-age-days 30
```

### 4. **State-Based Filtering**

Filter resources based on their current state.

#### **Include States**
```bash
# Only include running instances
python aws-cleanup.py ec2 full --include-states running

# Only include available volumes
python aws-cleanup.py ec2 full --include-states available

# Only include active services
python aws-cleanup.py ecs full --include-states active
```

#### **Exclude States**
```bash
# Exclude stopped instances
python aws-cleanup.py ec2 full --exclude-states stopped terminated

# Exclude deleted resources
python aws-cleanup.py s3 full --exclude-states deleted
```

### 5. **Size-Based Filtering**

Filter resources based on their size (for applicable resources).

#### **Size Filters**
```bash
# Only include volumes larger than 100GB
python aws-cleanup.py ec2 full --min-size-gb 100

# Only include volumes smaller than 1000GB
python aws-cleanup.py ec2 full --max-size-gb 1000

# Only include volumes between 50GB and 500GB
python aws-cleanup.py ec2 full --min-size-gb 50 --max-size-gb 500
```

## 🎯 **Common Use Cases**

### **1. Clean Up Development Resources**
```bash
# Clean up all development resources
python aws-cleanup.py ec2 full --include-tags Environment=development

# Clean up test resources but keep production
python aws-cleanup.py ec2 full --include-names "test-*" "dev-*" --exclude-tags Environment=production
```

### **2. Clean Up Old Resources**
```bash
# Clean up resources older than 30 days
python aws-cleanup.py ec2 full --min-age-days 30

# Clean up old test resources
python aws-cleanup.py ec2 full --include-tags Environment=test --min-age-days 7
```

### **3. Clean Up Stopped Resources**
```bash
# Clean up all stopped instances
python aws-cleanup.py ec2 full --include-states stopped

# Clean up stopped instances but keep production
python aws-cleanup.py ec2 full --include-states stopped --exclude-tags Environment=production
```

### **4. Clean Up Large Resources**
```bash
# Clean up large volumes (over 100GB)
python aws-cleanup.py ec2 full --min-size-gb 100

# Clean up large volumes but keep production
python aws-cleanup.py ec2 full --min-size-gb 100 --exclude-tags Environment=production
```

### **5. Clean Up Specific Projects**
```bash
# Clean up resources for a specific project
python aws-cleanup.py ec2 full --include-tags Project=myproject

# Clean up resources for multiple projects
python aws-cleanup.py ec2 full --include-tags Project=project1 Project=project2
```

### **6. Clean Up Backup Resources**
```bash
# Clean up backup resources
python aws-cleanup.py s3 full --include-names "*backup*" "*snapshot*"

# Clean up old backup resources
python aws-cleanup.py s3 full --include-names "*backup*" --min-age-days 30
```

## 🔧 **Configuration File Filtering**

You can also define filters in a configuration file:

```yaml
filters:
  tags:
    include:
      - "Environment=production"
      - "Project=myproject"
    exclude:
      - "Protected=true"
      - "Critical=true"
  
  names:
    include_patterns:
      - "prod-*"
      - "myapp-*"
    exclude_patterns:
      - "test-*"
      - "dev-*"
  
  age:
    min_age_days: 7
    max_age_days: 365
  
  states:
    include:
      - "running"
      - "available"
    exclude:
      - "stopped"
      - "terminated"
```

Then use it with:
```bash
python aws-cleanup.py ec2 full --config my-config.yaml
```

## 🎯 **Filtering Examples by Service**

### **EC2 Instances**
```bash
# Clean up old stopped instances
python aws-cleanup.py ec2 full --include-states stopped --min-age-days 7

# Clean up development instances
python aws-cleanup.py ec2 full --include-tags Environment=development

# Clean up instances by name pattern
python aws-cleanup.py ec2 full --include-names "test-*" "dev-*"

# Clean up large instances
python aws-cleanup.py ec2 full --min-size-gb 100
```

### **S3 Buckets**
```bash
# Clean up test buckets
python aws-cleanup.py s3 full --include-names "test-*" "dev-*"

# Clean up old buckets
python aws-cleanup.py s3 full --min-age-days 30

# Clean up buckets with specific tags
python aws-cleanup.py s3 full --include-tags Environment=development
```

### **RDS Instances**
```bash
# Clean up old RDS instances
python aws-cleanup.py rds full --min-age-days 30

# Clean up test RDS instances
python aws-cleanup.py rds full --include-tags Environment=test

# Clean up large RDS instances
python aws-cleanup.py rds full --min-size-gb 100
```

### **ECS Resources**
```bash
# Clean up stopped ECS services
python aws-cleanup.py ecs full --include-states stopped

# Clean up test ECS resources
python aws-cleanup.py ecs full --include-tags Environment=test
```

## ⚠️ **Safety Tips**

### **1. Always Use Dry Run First**
```bash
# Test your filters with dry run
python aws-cleanup.py ec2 full --include-tags Environment=test --dry-run
```

### **2. Start with Specific Filters**
```bash
# Start with very specific filters
python aws-cleanup.py ec2 full --include-names "test-instance-*" --dry-run
```

### **3. Use Exclude Filters for Safety**
```bash
# Exclude important resources
python aws-cleanup.py ec2 full --exclude-tags Protected=true Critical=true
```

### **4. Combine Multiple Filters**
```bash
# Use multiple filters for precision
python aws-cleanup.py ec2 full --include-tags Environment=test --exclude-tags Protected=true --min-age-days 7
```

## 🔍 **Debugging Filters**

### **Enable Verbose Logging**
```bash
# See which resources are filtered out
python aws-cleanup.py ec2 full --include-tags Environment=test --verbose
```

### **Check Filter Results**
The tool will show you:
- Total resources found
- Resources after filtering
- Which resources were filtered out (in debug mode)

## 📊 **Filter Performance**

- **Tag Filters**: Fast, uses AWS API filtering
- **Name Filters**: Fast, uses pattern matching
- **Age Filters**: Medium speed, requires date parsing
- **State Filters**: Fast, uses AWS API filtering
- **Size Filters**: Medium speed, requires size calculation

## 🎯 **Best Practices**

1. **Always test with `--dry-run` first**
2. **Use specific filters rather than broad ones**
3. **Combine include and exclude filters for precision**
4. **Use configuration files for complex filtering**
5. **Monitor the filtering results with verbose logging**
6. **Start with small, specific cleanup operations**
7. **Keep important resources tagged appropriately**

This filtering system gives you complete control over which resources are cleaned up, making the tool safe and precise for production use!
