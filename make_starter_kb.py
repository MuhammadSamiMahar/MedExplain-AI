"""Writes the starter knowledge base (general-education notes written for this project).
Run once: python make_starter_kb.py   (fetch_kb.py then adds real MedlinePlus documents)"""
from pathlib import Path

NOTES = {
    "hemoglobin": ("Hemoglobin (Hb)", "Blood tests",
        "Hemoglobin is a protein inside red blood cells that carries oxygen from the lungs to the rest of the body and brings carbon dioxide back to the lungs. A hemoglobin test measures how much of this protein is in the blood. A result below a laboratory's reference range can have several possible causes, such as low iron, blood loss, or long-term illness, and a result above the range can also have several causes. Only a healthcare professional can interpret the result together with symptoms and other tests. Reference ranges differ between laboratories and depend on age and sex."),
    "anemia": ("Anemia", "Blood conditions",
        "Anemia means the body has fewer healthy red blood cells or less hemoglobin than it needs, so tissues may receive less oxygen. Symptoms can include tiredness, weakness, pale skin and shortness of breath, but some people have no symptoms. There are many types and causes, including low iron, low vitamin B12 or folate, blood loss and chronic disease. Doctors usually diagnose anemia using blood tests such as a complete blood count together with a medical history and examination."),
    "wbc": ("White blood cell (WBC) count", "Blood tests",
        "White blood cells are part of the immune system and help the body fight infections. A WBC count measures how many white blood cells are in a sample of blood. Counts outside a laboratory's reference range can be linked to infections, inflammation, medicines, or other conditions, and the result alone does not show the cause. A doctor interprets the count together with symptoms and other tests such as the differential count."),
    "platelets": ("Platelet count", "Blood tests",
        "Platelets are small blood cell fragments that help the blood clot and stop bleeding. A platelet count measures how many platelets are in the blood. Counts below or above the reference range can have many different causes, and the result needs to be interpreted by a doctor with other findings. People with a very low platelet count may bruise or bleed more easily."),
    "hematocrit": ("Hematocrit", "Blood tests",
        "Hematocrit is the percentage of the blood volume that is made up of red blood cells. It is usually reported together with hemoglobin as part of a complete blood count. A hematocrit below or above the reference range can have several causes, including dehydration, blood loss or other conditions, and it is interpreted together with other results by a doctor."),
    "cholesterol": ("Cholesterol: total, LDL and HDL", "Heart health",
        "Cholesterol is a waxy fat-like substance in the blood that the body needs to build cells. A lipid profile usually reports total cholesterol, LDL cholesterol, HDL cholesterol and triglycerides. LDL is often called the bad cholesterol because high levels can build up in artery walls over time, while HDL is often called the good cholesterol because it helps remove cholesterol from the blood. Targets depend on a person's overall heart risk, so a doctor decides what is appropriate for each person."),
    "triglycerides": ("Triglycerides", "Heart health",
        "Triglycerides are a type of fat found in the blood. The body makes them and also gets them from food, and unused calories are stored as triglycerides. They are measured as part of a lipid profile, often after fasting. Levels above the reference range can be influenced by diet, body weight, alcohol, diabetes and other factors, and a doctor interprets the result with other lipid values."),
    "blood_sugar": ("Fasting blood sugar (glucose)", "Diabetes",
        "A fasting blood sugar test measures the amount of glucose in the blood after a period without eating, usually at least eight hours. Glucose is the body's main source of energy. A fasting result above the reference range does not by itself confirm diabetes. Doctors usually confirm abnormal results with repeat testing or other tests such as HbA1c, and then decide what the result means for the person."),
    "diabetes_types": ("Type 1 and Type 2 diabetes", "Diabetes",
        "Diabetes is a condition in which the body has trouble controlling the level of sugar in the blood. In type 1 diabetes the immune system damages the cells in the pancreas that make insulin, so the body makes little or no insulin. In type 2 diabetes the body does not respond well to insulin and over time may not make enough of it, and it is more common and often linked to age, weight and family history. Treatment plans differ and are decided by a healthcare professional."),
    "blood_pressure": ("Blood pressure", "Heart health",
        "Blood pressure is the force of blood pushing against the walls of the arteries as the heart pumps. It is written as two numbers: the systolic pressure when the heart beats over the diastolic pressure when the heart rests between beats. Blood pressure that stays high over time is called hypertension and can raise the risk of heart disease and stroke, often without symptoms. A diagnosis needs repeated measurements by a healthcare professional."),
    "liver_enzymes": ("Liver enzymes: ALT and AST", "Liver health",
        "ALT and AST are enzymes found mainly in the liver. When liver cells are irritated or damaged, these enzymes can leak into the blood, so levels above a laboratory's reference range may suggest the liver needs further assessment. Raised levels can have many causes, including medicines, alcohol, fatty liver and infections, so a doctor interprets them together with symptoms and other tests."),
    "albumin_bilirubin": ("Albumin and bilirubin", "Liver health",
        "Albumin is a protein made by the liver that helps keep fluid in the blood vessels and carries substances around the body. Bilirubin is a yellow substance made when old red blood cells are broken down and is processed by the liver. Results outside the reference range can have many causes, including liver, kidney, nutritional or blood conditions, and they are interpreted by a doctor together with other liver tests."),
    "vitamin_d": ("Vitamin D", "Nutrition",
        "Vitamin D helps the body absorb calcium and supports healthy bones, muscles and the immune system. The body makes vitamin D when skin is exposed to sunlight, and it is also found in some foods and supplements. A blood test can measure vitamin D, and results below the reference range can have several causes such as limited sun exposure or diet. A doctor decides whether any treatment is needed."),
    "migraine": ("Migraine", "Neurological conditions",
        "Migraine is a type of headache that often causes throbbing pain, usually on one side of the head. It can come with nausea, vomiting, and sensitivity to light and sound. Some people notice warning signs called aura, such as flashing lights, before the headache starts. A sudden, very severe headache, or a headache with weakness, confusion, trouble speaking or fever, needs urgent medical attention."),
}

kb = Path("knowledge_base")
kb.mkdir(exist_ok=True)
for key, (title, topic, body) in NOTES.items():
    (kb / f"starter_{key}.txt").write_text(
        f"TITLE: {title}\nSOURCE: Starter notes (general education, written for this project)\n"
        f"URL: \nTOPIC: {topic}\nUPDATED: 2026-12-14\n\n{body}\n", encoding="utf-8")
print(f"Wrote {len(NOTES)} starter documents to knowledge_base/")
