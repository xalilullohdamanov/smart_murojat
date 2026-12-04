import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import joblib

# 1. Datasetni yuklash
df = pd.read_csv("dataset.csv", encoding="utf-8-sig")
df = df.dropna(subset=["text", "bolim", "hissiyot", "muhimlik"]).reset_index(drop=True)

print(f"📊 Jami murojaatlar soni: {len(df)}")
print("\n--- Bo'limlar bo'yicha taqsimot ---")
print(df["bolim"].value_counts())
print("\n--- Hissiyot bo'yicha taqsimot ---")
print(df["hissiyot"].value_counts())
print("\n--- Muhimlik bo'yicha taqsimot ---")
print(df["muhimlik"].value_counts())

# 2. Matnlarni TF-IDF vektoriga o'tkazish (so'z va belgi n-grammlari ko'p tillilik uchun)
vectorizer = TfidfVectorizer(
    ngram_range=(1, 2),
    sublinear_tf=True,
    min_df=1,
    lowercase=True
)
X = vectorizer.fit_transform(df["text"])

def train_and_evaluate(target_col, model_filename):
    y = df[target_col]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    model = LogisticRegression(max_iter=1000, C=3.0, random_state=42)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\n✅ [{target_col.upper()}] Sinov aniqligi (Accuracy): {acc * 100:.2f}%")
    print(classification_report(y_test, y_pred, zero_division=0))

    # Yakuniy modelni barcha ma'lumotlarda qayta o'qitib saqlash
    final_model = LogisticRegression(max_iter=1000, C=3.0, random_state=42)
    final_model.fit(X, y)
    joblib.dump(final_model, model_filename)
    return final_model

# 3. 3 ta ko'rsatkich bo'yicha modellarni o'qitish va baholash
model_bolim = train_and_evaluate("bolim", "model_bolim.pkl")
model_hissiyot = train_and_evaluate("hissiyot", "model_hissiyot.pkl")
model_muhimlik = train_and_evaluate("muhimlik", "model_muhimlik.pkl")

# 4. Vectorizerni saqlash
joblib.dump(vectorizer, "vectorizer.pkl")
print("\n🎉 Barcha ML modellar va vectorizer.pkl muvaffaqiyatli saqlandi!")

# 5. Ko'p tilli (UZ / RU / EN) nazorat testi
test_samples = [
    "Ertaga dars qaysi auditoriyada bo'ladi?",
    "Imtihon bahom noto'g'ri qo'yilgan, juda noroziman, tezda ko'rib chiqing!",
    "Когда будет готово направление на производственную практику?",
    "Thank you very much, the lectures are super clear and helpful!",
    "My scholarship hasn't arrived yet, please check urgently!"
]
print("\n--- Namuna test natijalari (UZ / RU / EN) ---")
for text in test_samples:
    vec = vectorizer.transform([text])
    b = model_bolim.predict(vec)[0]
    h = model_hissiyot.predict(vec)[0]
    m = model_muhimlik.predict(vec)[0]
    print(f"📝 '{text}'\n   -> Bo'lim: {b} | Hissiyot: {h} | Muhimlik: {m}")
