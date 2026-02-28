from ragas import Dataset
import json
def load_dataset():
    dataset = Dataset(
        name="my_evaluation",
        backend="local/csv",
        root_dir=".",
    )
    with open("I:/CQAI/One - BOT/erp-bot/source/backend_QnA_Rag_module/src/rag_eval/ragas_dataset1.json") as f:
         samples=json.load(f)
    # Questions from Safety & Security Manual
   

    
    

    
    # Add all samples to dataset
    for sample in samples:
        row = {
            "user_input": sample["user_input"],
            #"grading_notes": sample["grading_notes"]
            "reference":sample["reference"],
            "reference_contexts":sample["reference_contexts"]
        }
        dataset.append(row)
    dataset.save()
    return dataset

# Usage example
if __name__ == "__main__": 
    dataset = load_dataset()
    print(f"Dataset created with {len(dataset)} questions")
    
    # Display first few samples
    for i, sample in enumerate(dataset[:3]):
        print(f"\nSample {i+1}:")
        print(f"Question: {sample['question']}")
        print(f"Grading Notes: {sample['grading_notes']}")




""" 

 safety_security_samples = [
  {
    "question": "What are the four tiers in the data classification framework?",
    "reference_contexts": [
      "Data is classified into four tiers: -  Tier 1 – Public: Marketing assets, public documentation. -  Tier 2 – Internal: Internal  SOPs,  team  handbooks.  -  Tier  3  –  Confidential: Customer  records,  employee information, financial  data.  -  Tier 4 – Restricted: Highly sensitive PII,  biometric data,  cryptographic secrets, AI training datasets containing identifiers."
    ],
    "reference": "The four tiers are: Public, Internal, Confidential, and Restricted."
  },

  {
    "question": "What encryption standards are required for data at rest and in transit?",
    "reference_contexts": [
      "At Rest: AES-256 for all data storage (databases, blob storage, caches, backups).",
      "In Transit: TLS 1.2 or 1.3 for HTTPS, internal RPC, and inter-service communication."
    ],
    "reference": "Data at rest must use AES-256, and data in transit must use TLS 1.2 or 1.3."
  },

  {
    "question": "What are the fairness statistical thresholds for AI models?",
    "reference_contexts": [
      "Statistical thresholds:",
      "Equal opportunity difference must remain within ±5%.",
      "False positive/negative variances above 10% require mitigation."
    ],
    "reference": "Equal opportunity difference must be within ±5%, and FPR/FNR variances above 10% require mitigation."
  }
]


{
            "question": "What are the fairness statistical thresholds for AI models?",
            "grading_notes": "- Equal opportunity difference must remain within ±5% - False positive/negative variances above 10% require mitigation - Use fairness-enhancing techniques like re-weighting, de-biasing, and calibrated equalized odds"
        },
        {
            "question": "What are the prohibited AI use cases according to the manual?",
            "grading_notes": "- Real-time biometric surveillance - Automated decision-making without user notification - Creating misinformation or impersonation content - Training models on private user data without consent"
        },


{
            "question": "What is the incident response workflow and timeline for P0 incidents?",
            "grading_notes": "- Workflow: Identify → Triage & classify → Contain threat → Eradicate root cause → Recover systems → Conduct PIR → Update runbooks - Notify security leadership within 30 minutes of P0 - Notify legal and PR for customer-impacting breaches - Notify regulators within required timelines (72 hours for GDPR)"
        },
        {
            "question": "What are the governance cadence requirements?",
            "grading_notes": "- Quarterly ethical review of all AI models - Bi-annual access reviews across all systems - Annual compliance audit for ISO 27001, SOC2 - Monthly vulnerability review and patch cadence"
        },
        {
            "question": "What are the key IAM requirements mentioned in the manual?",
            "grading_notes": "- Enforce least privilege across roles - SSO with OAuth2/SAML-based identity - MFA mandatory for admin and developer accounts - Session timeouts, password rotation, device verification - Quarterly access recertification"
        },
        {
            "question": "What are the GDPR compliance requirements outlined?",
            "grading_notes": "- Obtain affirmative consent before collecting PII - Implement data minimization - Provide user rights: Access, Rectification, Erasure, Data Portability - Maintain Record of Processing Activities (RoPA)"
        },


# Questions from PM Testing Strategies Document
    pm_testing_samples = [
        {
            "question": "What are the three main types of testing strategies covered?",
            "grading_notes": "- Unit testing: verify small units of code in isolation - Integration testing: validate interactions between modules - End-to-End (E2E) testing: validate full system behavior from user input through downstream effects"
        },
        {
            "question": "What evaluation metrics are used for classification models?",
            "grading_notes": "- Accuracy, precision, recall, F1-score - ROC AUC and PR AUC - For multi-class: confusion matrix analysis"
        },
        {
            "question": "What are the fairness metrics used in bias testing?",
            "grading_notes": "- Demographic parity: compare positive rates across groups - Equalized odds: compare TPR/FPR across groups - Calibration within groups - Counterfactual fairness checks where applicable"
        },
        {
            "question": "What mitigation strategies are recommended for bias?",
            "grading_notes": "- Pre-processing: re-sampling, re-weighting, data augmentation - In-processing: fairness-aware learning objectives or constraints - Post-processing: threshold adjustments per-group, calibrated score transformations"
        },
        {
            "question": "What are the types of robustness testing described?",
            "grading_notes": "- Adversarial testing: construct adversarial examples and measure degradation - Out-of-distribution (OOD) testing: test with OOD datasets - Input perturbation & noise tests: token swaps, blur, missing values - Fault injection & resilience: simulate service failures"
        },
        {
            "question": "What are the key components of the CI/CD pipeline?",
            "grading_notes": "- Pre-commit checks: linters, static analysis, unit tests - CI pipeline: unit + integration tests, security scans, build artifacts, model evaluation - Deployment pipeline: E2E tests in staging, canary deployment, shadow evaluation, production promotion"
        },
        {
            "question": "What metadata fields are recommended for RAG document ingestion?",
            "grading_notes": "- doc_id, chunk_id, section_id - title and tags - created_at, version, language - author information - Chunking: 150-450 tokens per chunk, preserve section headings"
        },
        {
            "question": "What is included in the UAT sign-off checklist?",
            "grading_notes": "- Product owner signs off - QA lead confirms test coverage and regression results - Security/Compliance approves data handling - Business KPIs met - No critical/high severity defects open - Model fairness criteria satisfied or documented with mitigation"
        },
    ]

    # Questions from CQAI Training Manual
    training_manual_samples = [
        {
            "question": "What is CQAI's training philosophy ratio between theory and practice?",
            "grading_notes": "- 30-70 ratio: 30% theory and concept introduction, 70% practical implementation and projects - Learn by doing approach - Real-world context for every concept - Progressive complexity building - Project-based learning milestones"
        },
        {
            "question": "What are the program types and their durations offered by CQAI?",
            "grading_notes": "- Foundational Programs: 8-12 weeks (Intro to AI, Python, ML Fundamentals, Data Science) - Advanced Programs: 12-16 weeks (Deep Learning, NLP, Computer Vision) - Specialized Programs: 6-8 weeks (Generative AI, AI for Healthcare/Agriculture, Quantum ML, MLOps) - Intensive Bootcamps: 4-6 weeks - Weekend/Part-Time: 16-20 weeks"
        },
        {
            "question": "What are the five levels in CQAI's core curriculum framework?",
            "grading_notes": "- Level 1: Foundations (Python, math for AI, data handling) - Level 2: Core Machine Learning (classical ML, ML pipeline) - Level 3: Deep Learning (neural networks, advanced architectures) - Level 4: Specialized Applications (NLP, Computer Vision, RL) - Level 5: Production and Deployment (MLOps, Responsible AI)"
        },
        {
            "question": "What is the typical class session format for a 3-hour session?",
            "grading_notes": "- 0-15 min: Review previous session, Q&A, recap - 15-45 min: New concept introduction with examples - 45-90 min: Live coding demonstration - 90-105 min: Break - 105-150 min: Hands-on lab work - 150-170 min: Problem-solving and troubleshooting - 170-180 min: Summary, assignments, next session preview"
        },
        {
            "question": "What are the capstone project requirements?",
            "grading_notes": "- Addresses real-world problem - Demonstrates mastery of course concepts - Includes complete ML pipeline (data collection to deployment) - Well-documented code and methodology - Professional presentation and demonstration - Minimum 80 hours of work - Four project options: Industry-Sponsored, Research, Social Impact, or Open Innovation"
        },
        {
            "question": "What active learning techniques are used in CQAI training?",
            "grading_notes": "- Think-Pair-Share for problem-solving - Live Coding (real-time, not pre-written) - Code Review Sessions for peer learning - Lightning Talks (5-minute student presentations) - Debugging Challenges - Kaggle-Style Competitions for engagement"
        },
        {
            "question": "What learning objectives does the Python Programming for AI/ML course cover?",
            "grading_notes": "- Write clean, efficient Python code - Use Python data structures effectively - Handle files and data I/O - Utilize NumPy for numerical computing - Work with Pandas for data manipulation - Create visualizations (Matplotlib, Seaborn) - Understand OOP concepts - Use Git for version control - Work with Jupyter notebooks and virtual environments"
        },
        {
            "question": "What is CQAI's assessment philosophy?",
            "grading_notes": "- Continuous assessment (formative, not just summative) - Weekly assignments and code reviews - Project milestones with checkpoints - No single high-stakes exam - Competency-based progression (70% proficiency required) - Portfolio development emphasis - Peer assessment with structured rubrics - Self-reflection and metacognition"
        },
    ]

    # Questions from CQAI Employee Handbook
    employee_handbook_samples = [
        {
            "question": "What are CQAI's core business areas?",
            "grading_notes": "- AI Training and Education (comprehensive programs, certifications, workshops) - Industry Transition Programs (internships, job placement, portfolio development) - AI Solutions and Consulting (healthcare, agriculture, education, business intelligence) - Research and Innovation (Quantum ML, quantum computing applications, AI optimization)"
        },
        {
            "question": "What are CQAI's six core values?",
            "grading_notes": "- Innovation and Excellence - Education and Empowerment - Integrity and Ethics - Collaboration and Inclusion - Impact and Responsibility - Continuous Learning"
        },
        {
            "question": "What is CQAI's probationary period structure?",
            "grading_notes": "- Duration: 90 days from joining - 30-day check-in: Initial feedback - 60-day review: Progress assessment - 90-day evaluation: Final probation review and confirmation decision - Either party can terminate with one week notice during probation"
        },
        {
            "question": "What are the leave entitlements at CQAI?",
            "grading_notes": "- Earned Leave: 1.5 days/month (18 days/year), accumulate up to 30 days, encashable - Casual Leave: 12 days/year, cannot be carried forward - Sick Leave: 12 days/year, medical certificate for 3+ days - Special Leave: Maternity (26 weeks), Paternity (7 days), Bereavement (5 days), Marriage (5 days) - National and Festival Holidays: 10-12 per year"
        },
        {
            "question": "What health and insurance benefits does CQAI provide?",
            "grading_notes": "- Group Medical Insurance: ₹3,00,000 per annum, includes family coverage option, cashless at network hospitals, annual wellness check-ups - Personal Accident Insurance: ₹5,00,000 coverage, 24/7 worldwide - Optional Term Life Insurance with group rates"
        },
        {
            "question": "What is CQAI's remote and hybrid work policy?",
            "grading_notes": "- Eligible roles: Research Scientists, Content Developers, some engineering, marketing roles - Not eligible: Training delivery, student support, roles needing specialized equipment - Minimum 2-3 days/week in office - Core collaboration days: Tuesday and Thursday - Requirements: reliable internet (20+ Mbps), quiet workspace, available during core hours (10 AM - 4 PM IST)"
        },
        {
            "question": "What are the four career development paths at CQAI?",
            "grading_notes": "- Individual Contributor (IC) Track: Junior → Mid → Senior → Principal → Distinguished (technical expertise focus) - Management Track: Senior IC → Team Lead → Manager → Senior Manager → Director (people management) - Research Track: Research Associate → Research Scientist → Senior → Principal Scientist (research publication focus) - Training Track: Associate Trainer → Trainer → Senior Trainer → Principal Trainer → Training Lead (education impact)"
        },
        {
            "question": "What is CQAI's performance review structure?",
            "grading_notes": "- Continuous feedback through regular one-on-ones (bi-weekly/monthly) - Mid-Year Review in July: progress check, informal discussion - Annual Performance Review (Jan-Feb): comprehensive evaluation, salary and promotion decisions - 360-Degree Feedback for senior roles - Performance Improvement Plans (PIP) for underperformance: 60-90 days with clear goals"
        },
        
        marketing and brandin questions
        
        [
  {
    "question": "What minimum digital size must the brand logo maintain according to the guidelines?",
    "reference": "The minimum digital size for the logo is 24px height.",
    "reference_contexts": [
      "Maintain clear space equal to the height of the logo.\nMinimum digital size: 24px height.\nAvoid stretching, rotating, changing colors, or adding effects."
    ]
  },
  {
    "question": "Which primary colors are defined in the brand's official color palette?",
    "reference": "The primary colors are Brand Blue (#2563EB), Deep Black (#111827), and White (#FFFFFF).",
    "reference_contexts": [
      "Primary Colors: - Brand Blue: #2563EB - Deep Black: #111827 - White: #FFFFFF"
    ]
  },
  {
    "question": "What tone characteristics should the brand follow when writing marketing content?",
    "reference": "The tone should be Clear, Friendly, Confident, and Helpful.",
    "reference_contexts": [
      "3.1 Tone Characteristics\n\nClear: Avoid jargon unless needed.\nFriendly: Conversational yet professional.\nConfident: Communicate with certainty.\nHelpful: Provide value and guidance."
    ]
  },
  {
    "question": "What are the required aspect ratios for social media assets?",
    "reference": "The required aspect ratios are 1:1, 4:5, and 9:16.",
    "reference_contexts": [
      "4.1 Social Media Assets\n\nAspect ratios: 1:1, 4:5, 9:16.\nLogo must be placed top-left or bottom-right.\nMaintain 8–12% padding."
    ]
  },
  {
    "question": "What accessibility requirements must marketing content follow?",
    "reference": "Minimum color contrast 4.5:1, provide alt text for images, and avoid text embedded in images.",
    "reference_contexts": [
      "6.4 Accessibility Requirements\n\nMinimum color contrast 4.5:1.\nProvide alt text for images.\nAvoid text embedded in images."
    ]
  }
]
"""