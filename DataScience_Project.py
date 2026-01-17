
import requests
from bs4 import BeautifulSoup
import re
import csv
import pandas as pd


file_path = r"C:\Users\Leader Tech\Downloads\jobs_details.csv"
df = pd.read_csv(file_path)


print("Preview of the dataset:")
print(df.head())


print("\nDataset shape:")
print(f"Rows: {df.shape[0]}, Columns: {df.shape[1]}")


print("\nColumn types:")
print(df.dtypes)

print(df.columns)

missing_count = df.isna().sum()
missing_percentage = (df.isna().mean() * 100).round(2)
missing_summary = pd.DataFrame({
    "Missing Values": missing_count,
    "Missing (%)": missing_percentage
})
print("\nMissing values per column:")
print(missing_summary)


duplicates_count = df.duplicated().sum()
print(f"\nNumber of duplicated rows: {duplicates_count}")
if duplicates_count > 0:
    print("\nDuplicated rows:")
    print(df[df.duplicated()])


numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
outliers = {}
for col in numeric_cols:
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)
    IQR = Q3 - Q1
    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR
    outliers[col] = df[(df[col] < lower) | (df[col] > upper)][col].count()

print("\nNumber of outliers per numeric column:")
for col, count in outliers.items():
    print(f"{col}: {count}")


print("\nSample unique values per column (first 15 values):")
for col in df.columns:
    print(f"\nColumn: {col}")
    print(df[col].unique()[:15])


print("\n--- Summary of Issues Found ---")
print(f"Total missing values: {missing_count.sum()}")
print(f"Total duplicated rows: {duplicates_count}")
print("Outliers per numeric column:", outliers)


import pandas as pd
import re
import arabic_reshaper
from bidi.algorithm import get_display

print("Starting data cleaning...")

# ===============================
# دوال مساعدة
# ===============================

def parse_experience(exp):
    if pd.isna(exp):
        return 0, 0

    numbers = re.findall(r'\d+', str(exp))
    if len(numbers) >= 2:
        min_val = int(numbers[0])
        max_val = int(numbers[1])
        if min_val > max_val:
            min_val, max_val = max_val, min_val
        return min_val, max_val
    elif len(numbers) == 1:
        val = int(numbers[0])
        return val, val
    else:
        return 0, 0

def parse_salary(salary):
    if pd.isna(salary):
        return 0, 0, 1

    salary_str = str(salary).strip()
    if 'قابل للتفاوض' in salary_str:
        return 0, 0, 1

    numbers = re.findall(r'\d+', salary_str.replace(',', ''))
    if len(numbers) >= 2:
        return int(numbers[0]), int(numbers[1]), 0
    elif len(numbers) == 1:
        return int(numbers[0]), int(numbers[0]), 0
    else:
        return 0, 0, 0

def fix_arabic(text):
    if pd.isna(text) or not isinstance(text, str):
        return text
    reshaped_text = arabic_reshaper.reshape(text)
    bidi_text = get_display(reshaped_text)
    return bidi_text

# ===============================
# قراءة البيانات (لو من CSV أصلي)
# df = pd.read_csv("jobs_details.csv")
# ===============================

# مثال: نفترض df موجود مسبقًا
# -----------------------------------------------------------------
# هنا يبدأ كود التنظيف الأصلي بدون أي تعديل
# -----------------------------------------------------------------

print('Cleaning title column...')
df['title'] = df['title'].astype(str)
df['title'] = df['title'].str.replace(r'\(.*?\)', '', regex=True)
df['title'] = df['title'].str.replace(r'^[^(]*\)', '', regex=True)
df['title'] = df['title'].str.replace(r'[\(\)]', '', regex=True)
df['title'] = df['title'].str.replace(r"-.*?\.\.\.", "", regex=True)
df['title'] = df['title'].str.replace(r"-\s*$", "", regex=True)
df['title'] = df['title'].str.strip()

print("Fixing column names...")
df.columns = df.columns.str.strip()

print("Removing duplicates...")
df.drop_duplicates(inplace=True)

print("Processing job status & empty positions...")
if 'job status' in df.columns:
    df['job status'] = df['job status'].astype(str)
    mask = df['job status'].str.contains('وظيفة خالية', na=False)
    df.loc[mask, 'Empty Positions'] = df.loc[mask, 'job status'].str.extract(r'(\d+)')[0]
    df.loc[mask, 'job status'] = None

print("Cleaning text columns...")
text_cols_for_cleanup = [
    'title', 'company', 'location', 'job type', 'job status',
    'experience', 'salary', 'post time'
]
symbols_to_remove = r'(\u200e|LRM)'

for col in text_cols_for_cleanup:
    if col in df.columns:
        df[col] = df[col].astype(str)
        df[col] = df[col].str.replace(symbols_to_remove, '', regex=True)
        df[col] = df[col].str.replace('[،,]', '', regex=True).str.strip()
        df[col] = df[col].replace('nan', None)

print("Normalizing experience column...")
if 'experience' in df.columns:
    df['experience'] = df['experience'].astype(str)
    df['experience'] = df['experience'].str.replace('سنة', '1')
    df['experience'] = df['experience'].str.replace('سنتان', '2')
    df['experience'] = df['experience'].str.replace('سنوات', '')
    df['experience'] = df['experience'].str.replace('خبرة', '')

print("Cleaning location column...")
if 'location' in df.columns:
    df['location'] = df['location'].astype(str)
    df['location'] = df['location'].str.replace('^-', '', regex=True).str.strip()

print("Extracting minimum & maximum experience...")
df[['min_experience_years', 'max_experience_years']] = df['experience'].apply(
    lambda x: pd.Series(parse_experience(x))
)

print("Extracting salary info...")
df[['min_salary_EGP', 'max_salary_EGP', 'is_negotiable']] = df['salary'].apply(
    lambda x: pd.Series(parse_salary(x))
)

print("Removing rows missing company or job type...")
df.dropna(subset=['company', 'job type'], inplace=True)

print("Converting numeric columns to integers...")
if 'Empty Positions' in df.columns:
    df['Empty Positions'] = df['Empty Positions'].fillna(0)

integer_cols = [
    'min_experience_years', 'max_experience_years',
    'min_salary_EGP', 'max_salary_EGP',
    'is_negotiable', 'Empty Positions'
]
for col in integer_cols:
    if col in df.columns:
        df[col] = df[col].astype('int64')

print("Converting categorical columns...")
categorical_features = [
    'title', 'company', 'location', 'job type',
    'job status', 'post time'
]
for col in categorical_features:
    if col in df.columns:
        df[col] = df[col].astype('category')

print("Processing location into governorate + area...")
governorates = [
    'القاهرة','الجيزة','الإسكندرية','الاسكندرية','اسكندرية','إسكندرية',"القليوبية",
    'الدقهلية','الشرقية','الغربية','المنيا','المنوفية','الفيوم','قنا','سوهاج',
    'أسيوط','اسيوط','كفر الشيخ','البحيرة','بني سويف','دمياط','بورسعيد',
    'الإسماعيلية','الاسماعيلية','السويس','الاقصر','الأقصر','أسوان','اسوان',
    'مطروح','شمال سيناء','جنوب سيناء','البحر الأحمر','الوادي الجديد'
]

def split_location(text):
    if pd.isna(text) or str(text).strip() == "":
        return pd.Series([None, None])
    original = str(text).strip()
    multi_word_govs = [g for g in governorates if " " in g]
    for gov in multi_word_govs:
        if gov in original:
            area = original.replace(gov, "").strip() or None
            return pd.Series([gov, area])
    for gov in governorates:
        if gov in original.split():
            parts = [w for w in original.split() if w != gov]
            area = " ".join(parts).strip() or None
            return pd.Series([gov, area])
    return pd.Series([None, original])

df['location'] = df['location'].astype(str)
df[['governorate', 'area']] = df['location'].apply(split_location)
df['governorate'] = df['governorate'].fillna('خارج مصر')
df['area'] = df['area'].fillna('_')

print("Dropping original columns...")
df.drop(columns=['experience', 'salary', 'location', 'job status'], errors='ignore', inplace=True)

# ===============================
# إضافة عمود Feild_Fixed من العنوان بعد التنظيف
# ===============================
def map_field(title):
    title = str(title).lower()
    if 'مبرمج' in title or 'developer' in title or 'it' in title:
        return 'IT'
    elif 'مصمم' in title or 'design' in title:
        return 'Design'
    elif 'مبيعات' in title or 'sales' in title:
        return 'Sales'
    elif 'ادخال بيانات' in title or 'data entry' in title:
        return 'Data Entry'
    else:
        return 'Other'

df['Feild_Fixed'] = df['title'].apply(map_field)
df['Feild_Fixed'] = df['Feild_Fixed'].apply(fix_arabic)
# ===============================

print("Saving cleaned file...")
df.to_csv("jobs_details_cleaned_final.csv", index=False, encoding='utf-8')

# ===============================
# إنشاء عمود Feild_Fixed من العنوان
# ===============================

# أولًا نعرف دالة بسيطة لتصنيف المجال (تقديري حسب العنوان)
def map_field(title):
    title_lower = str(title).lower()
    if any(x in title_lower for x in ['مبرمج', 'developer', 'laravel', 'python', 'java']):
        return 'برمجة'
    elif any(x in title_lower for x in ['مصمم', 'design', 'graphic']):
        return 'تصميم'
    elif any(x in title_lower for x in ['مبيعات', 'sales', 'تسويق']):
        return 'مبيعات'
    elif any(x in title_lower for x in ['ادخال بيانات', 'data entry']):
        return 'ادخال بيانات'
    elif any(x in title_lower for x in ['support', 'helpdesk', 'it']):
        return 'دعم فني'
    else:
        return 'أخرى'

# تطبيق التصنيف
df['Feild_Fixed'] = df['title'].apply(map_field)

# بعدين نصحح اللغة العربية للعرض
import arabic_reshaper
from bidi.algorithm import get_display

df['Feild_Fixed'] = df['Feild_Fixed'].apply(lambda x: get_display(arabic_reshaper.reshape(str(x))))


print("------------------------------------------------------------")
print("Data cleaning completed successfully.")
print("Your cleaned file is saved as: jobs_details_cleaned_final.csv")
print("------------------------------------------------------------")

import matplotlib.pyplot as plt
import seaborn as sns
import arabic_reshaper
from bidi.algorithm import get_display
import numpy as np
import pandas as pd



numeric_features = df.select_dtypes(include=['int64', 'float64']).columns
df_temp = df.copy()


if 'min_salary_EGP' in numeric_features:
    df_temp['min_salary_EGP'] = df_temp['min_salary_EGP'].replace(0, np.nan)

summary = df_temp[numeric_features].describe()
summary.loc['median'] = df_temp[numeric_features].median()

pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)

print("\nNumeric Features Summary (Excluding 0 from salary):")
print("-" * 60)
print(summary)



sns.histplot(
    df['min_experience_years'],
    bins=range(0, df['min_experience_years'].max() + 2),
    kde=False,
    color='skyblue'
)

plt.title('Job Distribution by Minimum Experience', fontsize=16)
plt.xlabel('min_experience_years', fontsize=12)
plt.ylabel('Number of Jobs', fontsize=12)
plt.xticks(range(0, df['min_experience_years'].max() + 1))
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.show()



def fix_arabic(text):
    if pd.isna(text) or not isinstance(text, str):
        return text
    reshaped_text = arabic_reshaper.reshape(text)
    bidi_text = get_display(reshaped_text)
    return bidi_text

df.columns = df.columns.str.strip()


if 'Feild' in df.columns:
    df['Feild'] = df['Feild'].astype(str)

df_for_viz = df[df['min_salary_EGP'] != 0].copy()

df_for_viz['Feild_Fixed'] = df_for_viz['Feild_Fixed'].apply(fix_arabic)

top_feilds_fixed = df_for_viz['Feild_Fixed'].value_counts().nlargest(10).index
df_top_feilds = df_for_viz[df_for_viz['Feild_Fixed'].isin(top_feilds_fixed)]

plt.figure(figsize=(12, 7))
sns.set_theme(style="whitegrid")


df_top_feilds['Feild_Fixed_RTL'] = df_top_feilds['Feild_Fixed'].apply(fix_arabic)
top_feilds_fixed_rtl = [fix_arabic(f) for f in top_feilds_fixed]

sns.boxplot(
    data=df_top_feilds,
    x='Feild_Fixed_RTL',
    y='min_salary_EGP',
    palette='tab10',
    order=top_feilds_fixed_rtl
)

plt.title('Salary distribution by field of work', fontsize=16)
plt.xlabel('Feild', fontsize=12)
plt.ylabel('min_salary_EGP', fontsize=12)
plt.xticks(rotation=45, ha='right')
plt.tight_layout()
plt.show()



def fix_arabic(text):
    if pd.isna(text) or not isinstance(text, str):
        return text
    reshaped_text = arabic_reshaper.reshape(text)
    bidi_text = get_display(reshaped_text)
    return bidi_text

plt.rcParams['font.family'] = 'Arial'

top_companies = df['company'].value_counts().nlargest(10)

company_names_fixed = [fix_arabic(name) for name in top_companies.index]
job_counts = top_companies.values

colors = sns.light_palette("blue", n_colors=len(job_counts), reverse=True)

plt.figure(figsize=(12, 6))
sns.set_theme(style="whitegrid")

sns.barplot(
    x=company_names_fixed,
    y=job_counts,
    palette=colors
)

plt.title('Top 10 Companies by Number of Job Openings', fontsize=16)
plt.xlabel('Company', fontsize=12)
plt.ylabel('Number of Jobs', fontsize=12)
plt.xticks(rotation=45, ha='right')
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.show()


numeric_df_filtered = df[['min_experience_years', 'max_experience_years', 
                          'min_salary_EGP', 'max_salary_EGP']].copy()


numeric_df_filtered = numeric_df_filtered[
    (numeric_df_filtered['min_salary_EGP'] != 0) & 
    (numeric_df_filtered['min_experience_years'] != 0)
]

if numeric_df_filtered.empty:
    print("Cannot run advanced EDA. No jobs found with both salary and experience.")
else:


    print("\n--- PLOTTING: CORRELATION MATRIX (HEATMAP) ---")
    
    correlation_matrix = numeric_df_filtered.corr()

    plt.figure(figsize=(10, 8))
    sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt=".2f", 
                linewidths=.5, linecolor='black',
                annot_kws={"size": 10})
    
    plt.title(fix_arabic('مصفوفة الارتباط بين الرواتب والخبرة'), fontsize=16)
    plt.show() # 


    print("\n--- PLOTTING: SALARY VS EXPERIENCE (SCATTERPLOT) ---")

    plt.figure(figsize=(10, 6))
    sns.scatterplot(
        data=numeric_df_filtered,
        x='min_experience_years',
        y='min_salary_EGP',
        hue='min_salary_EGP',
        palette='viridis',
        size='min_salary_EGP', 
        sizes=(20, 200),
        legend=False
    )
    
    plt.title(fix_arabic('العلاقة بين الحد الأدنى للخبرة والحد الأدنى للراتب'), fontsize=16)
    plt.xlabel(fix_arabic('الحد الأدنى لسنوات الخبرة'))
    plt.ylabel(fix_arabic('الحد الأدنى للراتب (جنيه مصري)'))
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.show()

print("\nTask for Person 4 (Advanced EDA) is now complete.")

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from xgboost import XGBClassifier

# ============================
# 1) Filter data
# ============================
df_class = df[df['min_salary_EGP'] > 0].copy()

# Create salary category labels
df_class['salary_category'] = pd.qcut(
    df_class['min_salary_EGP'],
    q=3,
    labels=['Low', 'Medium', 'High']
)

# ============================
# 2) Feature Engineering
# ============================
numeric_cols = ['min_experience_years', 'max_experience_years', 'Empty Positions', 'is_negotiable']

# Add engineered features
df_class['avg_experience'] = (df_class['min_experience_years'] + df_class['max_experience_years']) / 2
df_class['exp_range'] = df_class['max_experience_years'] - df_class['min_experience_years']
df_class['salary_per_position'] = df_class['min_salary_EGP'] / (df_class['Empty Positions'] + 1)

numeric_cols += ['avg_experience', 'exp_range', 'salary_per_position']

categorical_cols = ['title', 'company', 'governorate', 'area', 'Feild_Fixed']

# Fill numeric
df_class[numeric_cols] = df_class[numeric_cols].fillna(0)

# Fill categorical safely
for col in categorical_cols:
    if col in df_class.columns:
        if pd.api.types.is_categorical_dtype(df_class[col]):
            df_class[col] = df_class[col].cat.add_categories(['Unknown'])
        df_class[col] = df_class[col].fillna('Unknown')

# ============================
# 3) Target Encoding for categorical features
# ============================
for col in categorical_cols:
    means = df_class.groupby(col)['min_salary_EGP'].mean()
    df_class[col+'_enc'] = df_class[col].map(means)

encoded_cols = [c+'_enc' for c in categorical_cols]

# ============================
# 4) Prepare X and y
# ============================
X = df_class[numeric_cols + encoded_cols].copy()
y = df_class['salary_category']

# Encode target as integers (required for XGBoost)
le_y = LabelEncoder()
y_enc = le_y.fit_transform(y)

# ============================
# 5) Train-test split
# ============================
X_train, X_test, y_train, y_test = train_test_split(
    X, y_enc, test_size=0.2, random_state=42, stratify=y_enc
)

# ============================
# 6) Train XGBoost Classifier
# ============================
model = XGBClassifier(
    n_estimators=500,
    max_depth=6,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    eval_metric='mlogloss',
    use_label_encoder=False,
    random_state=42
)

model.fit(X_train, y_train)

# ============================
# 7) Evaluation
# ============================
y_pred_enc = model.predict(X_test)
y_pred = le_y.inverse_transform(y_pred_enc)  # ترجمة الأرقام للـlabels الأصلية
y_test_labels = le_y.inverse_transform(y_test)

print("\n=== Classification Report ===")
print(classification_report(y_test_labels, y_pred))
print("Accuracy:", accuracy_score(y_test_labels, y_pred))
print("\n=== Confusion Matrix ===")
print(confusion_matrix(y_test_labels, y_pred))
# ===============================
# Complete Processing + Classification + Regression Pipeline
# ===============================
# ==========================
# Classification Pipeline (Safe)
# ==========================



# =========================
# Enhanced Regression Pipeline for MIN and MAX Salary
# =========================

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler, OneHotEncoder
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import warnings
warnings.filterwarnings("ignore")

# --- Configuration ---
targets = ['min_salary_EGP', 'max_salary_EGP']
numeric_cols_base = ['min_experience_years', 'max_experience_years', 'Empty Positions', 'is_negotiable']
categorical_cols = ['title', 'company', 'governorate', 'area', 'Feild_Fixed']
random_state = 42

# Helper to evaluate
def eval_print(y_true, y_pred, label="Model"):
    mae = mean_absolute_error(y_true, y_pred)
    mse = mean_squared_error(y_true, y_pred)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_true, y_pred)
    print(f"\n--- {label} evaluation ---")
    print(f"MAE: {mae:.2f}")
    print(f"MSE: {mse:.2f}")
    print(f"RMSE: {rmse:.2f}")
    print(f"R2: {r2:.4f}")
    return {'mae':mae, 'mse':mse, 'rmse':rmse, 'r2':r2}

# Ensure df exists
df = df.copy()

# Fill numeric NaNs with 0
df[numeric_cols_base] = df[numeric_cols_base].fillna(0)

# Fill categorical NaNs with 'Unknown'
for col in categorical_cols:
    df[col] = df[col].astype(str).fillna('Unknown')

# Feature engineering: add simple derived features
df['experience_range'] = df['max_experience_years'] - df['min_experience_years']
df['is_single_position'] = (df['Empty Positions'] == 1).astype(int)
numeric_cols = numeric_cols_base + ['experience_range', 'is_single_position']

# Store results
models_results = {}

for target in targets:
    print(f"\n\n########## Processing target: {target} ##########")

    df_work = df.copy()
    df_work = df_work[df_work[target].notna()]
    df_work = df_work[df_work[target] > 0]  # remove zero or negative salaries

    # Gentle outlier trimming (1.5*IQR on original scale)
    Q1 = df_work[target].quantile(0.05)
    Q3 = df_work[target].quantile(0.95)
    IQR = Q3 - Q1
    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR
    before = df_work.shape[0]
    df_work = df_work[(df_work[target] >= lower) & (df_work[target] <= upper)]
    after = df_work.shape[0]
    print(f"Rows before outlier trim: {before}, after trim: {after} (removed {before-after})")

    # Prepare X and y
    X = df_work[numeric_cols + categorical_cols].copy()
    y = df_work[target].copy()

    # Encode categorical features with LabelEncoder
    label_encoders = {}
    for col in categorical_cols:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col])
        label_encoders[col] = le

    # Scale numeric features
    scaler = StandardScaler()
    X[numeric_cols] = scaler.fit_transform(X[numeric_cols])

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=random_state
    )

    # Train models with tuned hyperparameters
    rf = RandomForestRegressor(n_estimators=500, max_depth=15, min_samples_leaf=5, random_state=random_state)
    gb = GradientBoostingRegressor(n_estimators=500, max_depth=5, learning_rate=0.05, random_state=random_state)

    rf.fit(X_train, y_train)
    gb.fit(X_train, y_train)

    # Predict
    y_pred_rf = rf.predict(X_test)
    y_pred_gb = gb.predict(X_test)

    # Evaluate
    res_rf = eval_print(y_test, y_pred_rf, label=f"{target} - RandomForest")
    res_gb = eval_print(y_test, y_pred_gb, label=f"{target} - GradientBoosting")

    # Choose best model by RMSE
    best_model = rf if res_rf['rmse'] <= res_gb['rmse'] else gb
    best_name = 'RandomForest' if best_model is rf else 'GradientBoosting'
    best_pred = y_pred_rf if best_model is rf else y_pred_gb
    best_metrics = res_rf if best_model is rf else res_gb

    # Show sample predictions
    sample_df = pd.DataFrame({'true': y_test.values, 'pred': best_pred}).reset_index(drop=True)
    print("\nSample true vs pred (first 8):")
    print(sample_df.head(8))

    # Save artifacts
    models_results[target] = {
        'model': best_model,
        'scaler': scaler,
        'label_encoders': label_encoders,
        'numeric_cols': numeric_cols,
        'categorical_cols': categorical_cols,
        'metrics': best_metrics,
        'prediction_sample': sample_df
    }

print("\n\nFinished training both models. Check models_results dict for saved artifacts and metrics.")
