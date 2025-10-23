import pandas as pd

df = pd.read_csv("lexter_copilot/agents/communication/laas_whatsapp_internal/analysis/triage_quality/df.csv")

pd.crosstab(df["Y_action"], df["Y_hat_action"])
round(pd.crosstab(df["Y_action"], df["Y_hat_action"], normalize="index"), 2)

for i, row in df[df["Y_action"] != df["Y_hat_action"]].iterrows():
    print(i)
    print("Texto:")
    print(row["mensagem"])
    print("Esperado:")
    print(row["Y_action"])
    print("Predito:")
    print(row["Y_hat_action"])
    print("\n\n")
