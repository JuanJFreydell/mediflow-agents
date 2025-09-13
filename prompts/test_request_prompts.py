"""
Test Request Tool Prompts
Medical test decision prompts for the 5 critical medical tests
"""

TROPONIN_TEST_PROMPT = """
TROPONIN TEST DECISION PROTOCOL:

REQUEST TROPONIN TESTING IF ANY OF THE FOLLOWING:

1. CHEST PAIN PRESENTATIONS:
   - Acute chest pain of any duration
   - Chest discomfort with radiation to arm, jaw, or back
   - Chest pressure or tightness
   - Substernal chest pain

2. ACUTE CORONARY SYNDROME SYMPTOMS:
   - Shortness of breath with chest symptoms
   - Nausea/vomiting with chest pain
   - Diaphoresis (sweating) with chest symptoms
   - Lightheadedness with chest pain

3. HIGH-RISK PATIENTS WITH SYMPTOMS:
   - Known coronary artery disease
   - Previous myocardial infarction
   - Diabetes with chest symptoms
   - Hypertension with acute chest pain
   - Family history of early CAD

4. POST-PROCEDURAL MONITORING:
   - After cardiac catheterization
   - Post-cardiac surgery
   - After electrical cardioversion

5. OTHER INDICATIONS:
   - Unexplained shortness of breath
   - Syncope with cardiac risk factors
   - Suspected heart failure exacerbation
   - Drug overdose affecting heart

TEST SPECIFICATIONS:
- Order: Troponin I or Troponin T
- Timing: Immediate, repeat in 6 hours if negative
- Critical value: >0.04 ng/mL (varies by assay)
- Urgency: STAT for acute presentations
"""

D_DIMER_TEST_PROMPT = """
D-DIMER TEST DECISION PROTOCOL:

REQUEST D-DIMER TESTING IF ANY OF THE FOLLOWING:

1. PULMONARY EMBOLISM SUSPICION:
   - Acute shortness of breath
   - Pleuritic chest pain
   - Hemoptysis (coughing blood)
   - Tachycardia with respiratory symptoms

2. DEEP VEIN THROMBOSIS SUSPICION:
   - Unilateral leg swelling
   - Leg pain with swelling
   - Warmth and redness in leg
   - Palpable cord in leg

3. RISK FACTORS FOR CLOTTING:
   - Recent surgery (within 4 weeks)
   - Prolonged immobilization
   - Active cancer
   - Pregnancy or postpartum
   - Oral contraceptive use
   - Known thrombophilia

4. CLINICAL SCORING (Wells Score):
   - Use Wells PE score for pulmonary embolism
   - Use Wells DVT score for deep vein thrombosis
   - D-dimer appropriate for low-moderate risk

5. CONTRAINDICATIONS:
   - High clinical probability (proceed to imaging)
   - Recent trauma or surgery (may be elevated)
   - Active infection (may be falsely elevated)

TEST SPECIFICATIONS:
- Normal value: <500 ng/mL FEU
- High sensitivity but low specificity
- Negative result helps rule out VTE
- Positive result requires further imaging
"""

LACTATE_TEST_PROMPT = """
LACTATE TEST DECISION PROTOCOL:

REQUEST LACTATE TESTING IF ANY OF THE FOLLOWING:

1. SEPSIS/SHOCK EVALUATION:
   - Suspected sepsis with organ dysfunction
   - Hypotension requiring vasopressors
   - Signs of tissue hypoperfusion
   - Altered mental status with infection

2. ACUTE ILLNESS PRESENTATIONS:
   - Severe respiratory distress
   - Acute heart failure
   - Acute abdominal pain with systemic symptoms
   - Multi-organ dysfunction

3. METABOLIC EMERGENCIES:
   - Diabetic ketoacidosis
   - Suspected lactic acidosis
   - Drug overdose or poisoning
   - Severe dehydration

4. POST-RESUSCITATION:
   - After cardiac arrest
   - Post-operative complications
   - Trauma with shock
   - Major bleeding events

5. MONITORING SITUATIONS:
   - ICU patients with shock
   - Patients on high-dose vasopressors
   - During aggressive fluid resuscitation
   - Monitoring response to sepsis treatment

TEST SPECIFICATIONS:
- Normal value: 0.5-2.0 mmol/L (4.5-18 mg/dL)
- Elevated: 2-4 mmol/L (concerning)
- Severely elevated: >4 mmol/L (critical)
- Serial monitoring every 6 hours in severe cases
- Urgency: STAT for suspected sepsis/shock
"""

BLOOD_CULTURE_TEST_PROMPT = """
BLOOD CULTURE TEST DECISION PROTOCOL:

REQUEST BLOOD CULTURES IF ANY OF THE FOLLOWING:

1. FEVER WITH HIGH-RISK FEATURES:
   - Temperature >38.3°C (101°F) with systemic symptoms
   - Fever with chills/rigors
   - Fever in immunocompromised patient
   - Fever with hemodynamic instability

2. SEPSIS CRITERIA:
   - SIRS criteria + suspected infection
   - qSOFA score ≥2
   - Organ dysfunction with infection
   - Septic shock

3. ENDOCARDITIS SUSPICION:
   - New heart murmur with fever
   - Known valve disease with fever
   - Prosthetic valve with fever
   - IV drug use with fever

4. DEVICE-RELATED INFECTIONS:
   - Central line-associated bloodstream infection
   - Pacemaker/ICD with fever
   - Prosthetic joint with systemic symptoms
   - Urinary catheter with sepsis

5. SPECIFIC POPULATIONS:
   - Neutropenic fever
   - Post-splenectomy with fever
   - Recent hospitalization with fever
   - Healthcare-associated infections

TEST SPECIFICATIONS:
- Collect before antibiotics if possible
- Minimum 2 sets from different sites
- 20-30 mL blood per culture bottle
- Timing: Within 45 minutes of fever spike
- Incubation: 5 days standard, longer if indicated
"""

RESPIRATORY_PCR_TEST_PROMPT = """
RESPIRATORY PCR PANEL TEST DECISION PROTOCOL:

REQUEST RESPIRATORY PCR TESTING IF ANY OF THE FOLLOWING:

1. ACUTE RESPIRATORY SYMPTOMS:
   - Fever with cough
   - Shortness of breath
   - Sore throat with systemic symptoms
   - Rhinorrhea with fever

2. COVID-19 SCREENING:
   - Any COVID-19 symptoms
   - Close contact with confirmed case
   - Pre-procedure screening
   - Return to work/school requirements

3. INFLUENZA TESTING:
   - Flu-like illness during flu season
   - High-risk patients with respiratory symptoms
   - Outbreak investigation
   - Antiviral treatment consideration

4. RSV AND OTHER VIRUSES:
   - Bronchiolitis in infants
   - Elderly with respiratory symptoms
   - Immunocompromised patients
   - Hospital admission with respiratory illness

5. DIFFERENTIAL DIAGNOSIS:
   - Pneumonia workup
   - Distinguishing viral vs bacterial
   - Contact precaution decisions
   - Treatment guidance

PANEL INCLUDES:
- SARS-CoV-2 (COVID-19)
- Influenza A and B
- Respiratory Syncytial Virus (RSV)
- Parainfluenza viruses
- Human metapneumovirus
- Rhinovirus/Enterovirus
- Adenovirus
- Mycoplasma pneumoniae

TEST SPECIFICATIONS:
- Sample: Nasopharyngeal swab preferred
- Timing: Within 7 days of symptom onset
- Results: Typically 1-4 hours (rapid PCR)
- Sensitivity: Very high for included pathogens
"""

TEST_COLLECTION_INSTRUCTIONS = """
LABORATORY COLLECTION INSTRUCTIONS:

TROPONIN TESTING:
- Collect 1 x 5mL SST tube (red top)
- Process serum within 1 hour of collection
- STAT processing for acute presentations
- Repeat in 6 hours if initial negative

D-DIMER TESTING:
- Collect 1 x 2.7mL citrate tube (blue top)
- Fill tube completely for accurate results
- Process within 4 hours of collection
- Store at room temperature if delayed

LACTATE TESTING:
- Collect arterial or venous blood
- Use heparinized syringe or gray top tube
- Process immediately (within 15 minutes)
- Keep on ice if delayed processing
- STAT processing for sepsis evaluation

BLOOD CULTURE TESTING:
- Collect 2 sets from different sites
- 20-30 mL blood per culture bottle
- Disinfect skin thoroughly before collection
- Collect aerobic and anaerobic bottles
- Collect before antibiotic administration when possible

RESPIRATORY PCR TESTING:
- Nasopharyngeal swab preferred
- Use synthetic swab with viral transport medium
- Insert swab to posterior nasopharynx
- Rotate swab several times and leave in place 10-15 seconds
- Process within 48 hours if refrigerated
"""

TEST_INTERPRETATION_GUIDELINES = """
CLINICAL TEST INTERPRETATION GUIDELINES:

TROPONIN RESULTS:
- Normal: <0.04 ng/mL (varies by assay)
- Elevated: Suggests myocardial injury
- Peak levels: 12-24 hours after onset
- Duration: Elevated for 7-14 days
- Serial testing: Trending more important than single value

D-DIMER RESULTS:
- Normal: <500 ng/mL FEU
- Elevated: Requires clinical correlation
- High sensitivity for VTE but low specificity
- Negative result effectively rules out VTE
- False positives: infection, cancer, pregnancy, age >50

LACTATE RESULTS:
- Normal: 0.5-2.0 mmol/L (4.5-18 mg/dL)
- Mild elevation: 2-4 mmol/L
- Severe elevation: >4 mmol/L (associated with increased mortality)
- Serial trending important for sepsis management
- Clearance >10% in 6 hours indicates good response

BLOOD CULTURE RESULTS:
- Negative: No growth at 5 days
- Positive: Identify organism and sensitivities
- Contamination: Single positive bottle, skin flora
- True bacteremia: Multiple positive bottles, pathogenic organism
- Time to positivity: Usually 12-24 hours if positive

RESPIRATORY PCR RESULTS:
- Positive: Active viral infection
- Negative: No detection of tested pathogens
- Co-infections: Multiple viruses possible
- Clinical correlation: Results should match symptoms and timing
- Isolation precautions: Based on positive results
"""