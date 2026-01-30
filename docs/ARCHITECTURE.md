#  ChurnGuard Architecture Documentation

## System Overview

ChurnGuard is a cloud-native MLOps pipeline built on Google Cloud Platform that provides end-to-end customer churn prediction and lifetime value estimation.

---

## Architecture Diagram

```

                      GOOGLE CLOUD PLATFORM                       

                                                                  
                  
     BigQuery     Vertex AI     Cloud     
    Data Lake             Workbench            Storage   
                                                         
    • Customer            • Training           • Models  
      Records             • Eval               • Logs    
    • Telemetry           • Notebooks          • Data    
                  
                                                              
                                                              
                                                              
                  
   Data Pipeline            Model              Model     
                           Registry           Artifacts  
    • ETL                                                
    • Validation          • Versions           • .pkl    
    • Transform           • Metadata           • Config  
                  
                                                                
                                                                
                                                
                            Vertex AI                         
                             Endpoint                         
                                                              
                            • REST API                        
                            • Auto-scale                      
                            • Monitoring                      
                                                
                                                                

                                   
                                   
                          
                            Client Apps 
                                        
                            • CRM       
                            • Dashboard 
                            • API Users 
                          
```

---

## Component Details

### 1. Data Layer (BigQuery)

**Purpose:** Centralized data warehouse for customer records

**Responsibilities:**
- Store raw customer data (demographics, services, billing)
- Handle SQL-based transformations
- Type casting and data validation
- Historical data versioning

**Key Tables:**
- `telco_retention.raw_customers` - Primary customer data
- `telco_retention.predictions` - Historical predictions
- `telco_retention.metrics` - Model performance tracking

**Sample Query:**
```sql
SELECT * EXCEPT(TotalCharges),
    COALESCE(SAFE_CAST(TotalCharges AS FLOAT64), 0.0) AS TotalCharges
FROM `project.telco_retention.raw_customers`
WHERE date >= '2024-01-01'
```

---

### 2. Processing Layer (Vertex AI Workbench)

**Purpose:** Model training and experimentation environment

**Responsibilities:**
- Data preprocessing and feature engineering
- Champion/Challenger model training
- Hyperparameter tuning
- Model evaluation and selection
- LTV calculation

**Key Components:**
- **Jupyter Notebooks:** Interactive development
- **Python Scripts:** Production-ready code
- **Training Jobs:** Managed training infrastructure

**Workflow:**
```
Raw Data → Preprocessing → Train/Test Split → Model Training → Evaluation → Registration
```

---

### 3. Storage Layer (Cloud Storage)

**Purpose:** Artifact and model persistence

**Bucket Structure:**
```
gs://project-churn-models/
 models/
    churn_v1/
       model.pkl
       metadata.json
    churn_v2/
    ltv_v1/
 data/
    processed/
 logs/
 experiments/
```

**Lifecycle Management:**
- Production models: Retained indefinitely
- Experiment artifacts: 90-day retention
- Logs: 30-day retention

---

### 4. Model Registry (Vertex AI Model Registry)

**Purpose:** Version control and metadata management for ML models

**Features:**
- **Version Tracking:** Multiple model versions with lineage
- **Metadata:** Training date, metrics, hyperparameters
- **Deployment Status:** Staging vs Production
- **Model Cards:** Documentation and evaluation reports

**Registry Entry Example:**
```json
{
  "display_name": "telco-churn-prediction",
  "version": "v2",
  "framework": "scikit-learn 1.2.0",
  "metrics": {
    "roc_auc": 0.834,
    "accuracy": 0.801
  },
  "created": "2026-01-15T10:30:00Z"
}
```

---

### 5. Deployment Layer (Vertex AI Endpoints)

**Purpose:** Real-time prediction serving

**Infrastructure:**
- **Machine Type:** n1-standard-2 (2 vCPU, 7.5GB RAM)
- **Auto-scaling:** 1-3 replicas based on traffic
- **Container:** sklearn-cpu.1-0 (pre-built Google container)
- **Health Checks:** Automated liveness/readiness probes

**API Specification:**

**Endpoint URL:**
```
POST https://REGION-aiplatform.googleapis.com/v1/projects/PROJECT/locations/REGION/endpoints/ENDPOINT_ID:predict
```

**Request Body:**
```json
{
  "instances": [
    [65.0, 1, 0, 29.85, 0, 1, 1, 0, ...]  // Feature vector
  ]
}
```

**Response:**
```json
{
  "predictions": [1],  // 1 = Churn, 0 = No Churn
  "deployed_model_id": "12345",
  "model_version": "v2"
}
```

**Performance SLA:**
- Latency: < 100ms (p99)
- Availability: 99.95%
- Throughput: 500 req/sec

---

## Data Flow

### Training Pipeline

```
1. [BigQuery] Query customer data
   ↓
2. [Workbench] Load into Pandas DataFrame
   ↓
3. [Python] Preprocess (encoding, splitting)
   ↓
4. [Scikit-learn/XGBoost] Train models
   ↓
5. [Python] Evaluate and select champion
   ↓
6. [Pickle] Serialize model
   ↓
7. [Cloud Storage] Upload artifact
   ↓
8. [Model Registry] Register version
   ↓
9. [Endpoint] Deploy for serving
```

### Prediction Pipeline

```
1. [Client] Send prediction request to endpoint
   ↓
2. [Endpoint] Load model from memory
   ↓
3. [Model] Generate prediction
   ↓
4. [Endpoint] Return JSON response
   ↓
5. [Client] Receive churn probability
   ↓
6. [BigQuery] (Optional) Log prediction for tracking
```

---

## Security & Compliance

### Authentication & Authorization

- **Service Accounts:** Dedicated accounts with minimal permissions
- **IAM Roles:**
  - `roles/bigquery.dataViewer` - Read customer data
  - `roles/storage.objectAdmin` - Manage model artifacts
  - `roles/aiplatform.user` - Deploy and predict

### Data Privacy

- **PII Handling:** customerID excluded from training
- **Data Encryption:** At-rest and in-transit encryption
- **Access Logging:** Cloud Audit Logs enabled
- **Retention:** Compliance with data retention policies

### Network Security

- **VPC:** Resources deployed in private VPC
- **Firewall Rules:** Restricted endpoint access
- **API Keys:** Required for prediction API

---

## Monitoring & Observability

### Metrics Tracked

**Model Performance:**
- Prediction latency (p50, p95, p99)
- Request throughput (QPS)
- Error rate
- Model accuracy (tracked over time)

**Infrastructure:**
- CPU/Memory utilization
- Replica count
- Endpoint availability

**Business Metrics:**
- Predictions per day
- Churn rate trends
- Intervention success rate

### Alerting

- Latency > 200ms for 5 minutes → Page on-call
- Error rate > 1% → Alert Slack
- Model accuracy drop > 5% → Email data science team

### Logging

- **Application Logs:** Cloud Logging
- **Prediction Logs:** BigQuery table
- **Audit Logs:** Cloud Audit Logs

---

## Scalability

### Current Capacity

- **Training:** Handles 10M+ customer records
- **Serving:** 850 predictions/second
- **Storage:** Unlimited (GCS)

### Scaling Strategy

**Horizontal Scaling:**
- Endpoint auto-scales 1-10 replicas
- Load balancer distributes traffic

**Vertical Scaling:**
- Upgrade to n1-standard-4 for higher throughput
- Use GPU instances for deep learning models

**Cost Optimization:**
- Use preemptible VMs for training
- Schedule endpoints during business hours
- Archive old models to Coldline storage

---

## Disaster Recovery

### Backup Strategy

- **Models:** Versioned in Model Registry + GCS
- **Data:** BigQuery automatic backups (7 days)
- **Config:** Stored in version control (Git)

### Recovery Procedures

**Endpoint Failure:**
1. Auto-heals within 5 minutes
2. Manual rollback to previous version if needed

**Data Loss:**
1. Restore from BigQuery backup
2. Re-run ETL pipeline if needed

**Complete Region Failure:**
1. Deploy to secondary region (us-east1)
2. Update DNS/load balancer
3. RTO: 4 hours, RPO: 24 hours

---

## Cost Analysis

### Monthly Operating Costs

| Component | Cost |
|-----------|------|
| Vertex AI Endpoint (n1-standard-2) | $127 |
| Cloud Storage (10GB models) | $0.20 |
| BigQuery (100GB data) | $5.00 |
| Training (2 runs/month) | $8.00 |
| Networking (1TB egress) | $12.00 |
| **Total** | **~$152/month** |

### Cost Optimization Recommendations

- Use committed use discounts (30% savings)
- Implement model caching
- Batch predictions when possible
- Auto-scale down during off-hours

---

## Technology Stack

### Infrastructure
- **Cloud Provider:** Google Cloud Platform
- **Region:** us-central1
- **Deployment:** Terraform (future)

### ML Frameworks
- **scikit-learn 1.2.0** - Random Forest
- **XGBoost 1.7.0** - Gradient Boosting
- **lifetimes 0.11.3** - LTV modeling

### Languages
- **Python 3.10** - Primary language
- **SQL** - Data queries

### DevOps Tools
- **Git** - Version control
- **Jupyter** - Interactive development
- **Cloud Build** - CI/CD (future)

---

## Future Architecture Enhancements

### Phase 2 (Q2 2026)
- [ ] Implement feature store (Feast)
- [ ] Add real-time streaming predictions (Pub/Sub)
- [ ] Deploy multi-region for high availability
- [ ] Add model explainability service (SHAP)

### Phase 3 (Q3 2026)
- [ ] Implement A/B testing framework
- [ ] Add data drift detection (Evidently AI)
- [ ] Build automated retraining pipeline
- [ ] Create customer-facing prediction API

### Phase 4 (Q4 2026)
- [ ] Deploy ML monitoring dashboard (Grafana)
- [ ] Implement causal ML for intervention impact
- [ ] Add multi-model ensemble predictions
- [ ] Build recommendation engine for retention

---

## References

- [Vertex AI Documentation](https://cloud.google.com/vertex-ai/docs)
- [MLOps Best Practices](https://cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning)
- [Model Serving Patterns](https://cloud.google.com/architecture/ml-on-gcp-best-practices)

---

**Last Updated:** January 2026
**Version:** 1.0.0
**Maintained By:** ML Engineering Team
