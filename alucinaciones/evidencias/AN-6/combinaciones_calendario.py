"""AN-6, F12: ¿existen en train (2021-06-01..2022-12-31) las combinaciones de calendario que crea apagar UNA entrada en el horizonte?
(Bogotá 11001; vacaciones del municipio.) Salida: por escenario, días del horizonte cambiados y cuántos quedan en una combinación
(festivo, puente, semana_santa, jueves_viernes_santo, fin_de_anio, vacaciones) que no aparece ni una vez en train."""
import datetime as dt
import pandas as pd
C = ["festivo", "puente", "semana_santa", "jueves_viernes_santo", "fin_de_anio", "vac"]
MUNS = ["11001", "15759", "52001", "52356", "76001"]
cal = pd.read_parquet("data/processed/m1/calendario.parquet")
for m in MUNS:
    c = cal.assign(vac=cal[f"vacaciones_escolares_{m}"].fillna(False).astype(bool))
    tr = c[(c.fecha >= dt.date(2021, 6, 1)) & (c.fecha <= dt.date(2022, 12, 31))]
    ho = c[(c.fecha > dt.date(2023, 12, 1)) & (c.fecha <= dt.date(2023, 12, 31))]
    vistas = set(map(tuple, tr[C].astype(bool).to_numpy()))
    print(m, "combinaciones en train:", len(vistas), "| base del horizonte fuera de train:", sum(tuple(x) not in vistas for x in ho[C].astype(bool).to_numpy()))
    for col in ["festivo", "puente", "fin_de_anio", "vac"]:
        z = ho[ho[col].astype(bool)].copy(); z[col] = False
        nuevas = [tuple(x) not in vistas for x in z[C].astype(bool).to_numpy()]
        print(f"   sin {col}: {len(z)} días cambiados, {sum(nuevas)} en combinaciones no vistas en train")
t = cal[(cal.fecha >= dt.date(2021, 6, 1)) & (cal.fecha <= dt.date(2022, 12, 31))]
print("train: festivos", int(t.festivo.sum()), "de ellos con puente", int((t.festivo & t.puente).sum()), "| puente sin festivo", int((t.puente & ~t.festivo).sum()))
