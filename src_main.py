# src_main.py
import pandas as pd
import os

def load_table(path_without_ext):
    """
    Try to load CSV first, if not present try XLSX.
    path_without_ext is like './data/user_referrals' (no extension)
    """
    csv_path = path_without_ext + '.csv'
    xlsx_path = path_without_ext + '.xlsx'
    if os.path.exists(csv_path):
        return pd.read_csv(csv_path)
    if os.path.exists(xlsx_path):
        return pd.read_excel(xlsx_path)
    raise FileNotFoundError(f"Neither {csv_path} nor {xlsx_path} were found.")

def ensure_dir(p):
    if not os.path.exists(p):
        os.makedirs(p, exist_ok=True)

def normalize_cols(df):
    df.columns = [c.strip().lower() for c in df.columns]
    return df

def safe_cast(df, cols):
    for c in cols:
        if c in df.columns:
            # convert to string safely
            df[c] = df[c].astype(str).fillna('')
    return df

def main():
    base = './data'           # relative path to your data folder
    out_dir = './output'
    ensure_dir(out_dir)

    # load tables (try CSV then XLSX)
    user_ref = load_table(os.path.join(base, 'user_referrals'))
    user_logs = load_table(os.path.join(base, 'user_logs'))
    paid_tx = load_table(os.path.join(base, 'paid_transactions'))
    ref_rewards = load_table(os.path.join(base, 'referral_rewards'))
    ref_status = load_table(os.path.join(base, 'user_referral_statuses'))
    # optional tables (if present)
    lead_log = None
    lead_path_csv = os.path.join(base, 'lead_log.csv')
    lead_path_xlsx = os.path.join(base, 'lead_log.xlsx')
    if os.path.exists(lead_path_csv) or os.path.exists(lead_path_xlsx):
        lead_log = load_table(os.path.join(base, 'lead_log'))

    # normalize column names
    for df in [user_ref, user_logs, paid_tx, ref_rewards, ref_status]:
        normalize_cols(df)
    if lead_log is not None:
        normalize_cols(lead_log)

    # safe cast some id columns to string to avoid merge type mismatch
    safe_cast(user_ref, ['referee_id','transaction_id','referral_reward_id','user_referral_status_id','referral_id'])
    safe_cast(user_logs, ['user_id'])
    safe_cast(paid_tx, ['transaction_id'])
    safe_cast(ref_rewards, ['id'])
    safe_cast(ref_status, ['id'])

    # Merge strategy:
    # Start from user_ref (base) and left-join enrichments
    df = user_ref.copy()

    # Many tables use 'referee_id' => merge with user_logs on referee_id -> user_id
    if 'referee_id' in df.columns and 'user_id' in user_logs.columns:
        df = df.merge(user_logs, left_on='referee_id', right_on='user_id', how='left', suffixes=('','_user'))

    # Merge by transaction_id if present
    if 'transaction_id' in df.columns and 'transaction_id' in paid_tx.columns:
        df = df.merge(paid_tx, on='transaction_id', how='left', suffixes=('','_tx'))
    else:
        # fallback: merge paid_tx by user_id when available
        if 'user_id' in paid_tx.columns and 'user_id' in df.columns:
            df = df.merge(paid_tx, on='user_id', how='left', suffixes=('','_tx'))

    # Merge referral rewards
    if 'referral_reward_id' in df.columns and 'id' in ref_rewards.columns:
        df = df.merge(ref_rewards, left_on='referral_reward_id', right_on='id', how='left', suffixes=('','_reward'))

    # Merge referral status
    if 'user_referral_status_id' in df.columns and 'id' in ref_status.columns:
        df = df.merge(ref_status, left_on='user_referral_status_id', right_on='id', how='left', suffixes=('','_status'))

    # Optionally merge lead_log if present and keys match
    if lead_log is not None:
        # try merge by lead_id or phone_number if found
        if 'lead_id' in df.columns and 'lead_id' in lead_log.columns:
            df = df.merge(lead_log, on='lead_id', how='left', suffixes=('','_lead'))
        elif 'phone_number' in df.columns and 'phone_number' in lead_log.columns:
            df = df.merge(lead_log, on='phone_number', how='left', suffixes=('','_lead'))

    # Basic cleaning: drop exact duplicate rows
    df = df.drop_duplicates()

    # Optionally filter rows: keep rows with any non-null activity indicator
    indicators = [c for c in df.columns if any(k in c for k in ['transaction','referral','created','joined','at','date','status'])]
    if indicators:
        mask = df[indicators].notnull().any(axis=1)
        df = df[mask]

    # Write final output
    final_path = os.path.join(out_dir, 'final_cleaned.csv')
    df.to_csv(final_path, index=False)
    print(f"Saved final cleaned file: {final_path} with {df.shape[0]} rows and {df.shape[1]} columns")

    # Profiling summary
    profile_rows = []
    for c in df.columns:
        profile_rows.append({
            'column': c,
            'dtype': str(df[c].dtype),
            'nulls': int(df[c].isnull().sum()),
            'distinct': int(df[c].nunique(dropna=True))
        })
    profile_df = pd.DataFrame(profile_rows)
    profile_df.to_csv(os.path.join(out_dir, 'data_profiling_summary.csv'), index=False)

    # Data dictionary (auto)
    dd = [{'column': c, 'type': str(df[c].dtype), 'description': 'auto-generated; inspect source CSVs'} for c in df.columns]
    pd.DataFrame(dd).to_excel(os.path.join(out_dir, 'data_dictionary.xlsx'), index=False)

if __name__ == '__main__':
    main()
