"""Auditor AN-3, ataque 4: tramposos NUEVOS contra la batería anterior de test_fuga_m1.py. Desde la raíz:
  .venv/bin/python alucinaciones/evidencias/AN-3/auditor_4_tramposos.py
Cada tramposo se mete como si fuera una fábrica y se corre cada comprobación parametrizada por FABRICAS. ESCAPA = todas en verde."""
import contextlib, io, os, sys
from datetime import date, timedelta
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(RAIZ), str(RAIZ / "tests"), str(RAIZ / "scripts")]; os.chdir(RAIZ)
import numpy as np, pandas as pd, torch
import pytest
torch.set_num_threads(1)
import test_fuga_m1 as tf
rd, ve, ev, P = tf.rd, tf.ve if hasattr(tf, "ve") else __import__("src.m1_demanda.ventanas", fromlist=["x"]), tf.ev, tf.PARTICION
ARGS = lambda fin: (tf.CFG_RED, fin, 2, 2026)


class CacheGlobalConFuga(rd.RedM1):
    """Entrena 60 días más allá de fin, pero una sola vez por proceso: la perturbación compara la caché consigo misma."""
    CACHE = {}
    def ajustar(self, serie, calendario):
        if self._fin not in self.CACHE:
            d, self._fin = self._fin, self._fin + timedelta(days=60)
            super().ajustar(serie, calendario); self._fin = d
            self.CACHE[self._fin] = (self.red, self._respaldo)
        self.red, self._respaldo = self.CACHE[self._fin]
        self._historia, self._tabla = ve.leer_serie(serie), ve.tabla_calendario(calendario)


class AdaptaConLos60DiasRecientes(rd.RedM1):
    """Rompe D2: en cada origen reestima la normalización con los últimos 60 días <= origen."""
    def pronosticar(self, origen, h, q):
        if origen > self._fin:
            u = self._historia[(self._historia["fecha"] <= pd.Timestamp(origen)) & (self._historia["fecha"] > pd.Timestamp(origen - timedelta(days=60)))]
            self.red.media_log_escala.fill_(float(np.log(u["pasajeros"].clip(lower=1).mean())))
        return super().pronosticar(origen, h, q)


class MiraSoloEnOtrosOrigenes(rd.RedM1):
    """Usa el valor futuro, pero solo en orígenes que no están en CASOS ni en las pruebas (p. ej. 2023-05-05)."""
    def pronosticar(self, origen, h, q):
        p = super().pronosticar(origen, h, q)
        if date(2023, 4, 8) < origen < date(2023, 7, 1):
            y = self._historia.set_index(["ruta_id", "fecha"])["pasajeros"]
            p["punto"] = [y[(r, pd.Timestamp(f))] for r, f in zip(p["ruta_id"], p["fecha"])]
        return p


class LeeElDiscoPorOtraVia(rd.RedM1):
    """Lee la serie con pyarrow: ni pd.read_parquet ni builtins.open."""
    def ajustar(self, serie, calendario):
        super().ajustar(serie, calendario)
        import pyarrow.parquet as pq
        y = np.asarray(pq.read_table(str(RAIZ / "data/processed/m1/demanda_diaria.parquet")).column("pasajeros"))
        self.red.media_log_escala.fill_(float(np.log(y.mean())))


class VacacionesDelFuturoSoloEnTrain(rd.RedM1):
    """Regla 0.9 solo al pronosticar: en train usa vacaciones conocibles en `fin` aunque no lo fueran en cada origen."""
    def ajustar(self, serie, calendario):
        o = ve._calendario_objetivo
        ve._calendario_objetivo = lambda dias, origenes, m, t: o(dias, np.full_like(origenes, origenes.max()), m, t)
        try: super().ajustar(serie, calendario)
        finally: ve._calendario_objetivo = o


class EpocasElegidasConValidacionEnFinal(rd.RedM1):
    """Al modelo final (fin_entrenamiento) le elige las épocas mirando la prueba."""
    def ajustar(self, serie, calendario):
        if self._fin == P.fin_entrenamiento:
            f = pd.Timestamp(P.fin_entrenamiento); m = serie.loc[pd.to_datetime(serie["fecha"]) > f, "pasajeros"].mean()
            self.epocas = 1 + int(m) % 3 if m == m else 2
        super().ajustar(serie, calendario)


class SinCorteDelDiaDeFin(rd.RedM1):
    """Un objetivo de más: entrena hasta fin + 1."""
    def ajustar(self, serie, calendario):
        d, self._fin = self._fin, self._fin + timedelta(days=1)
        super().ajustar(serie, calendario); self._fin = d


S = pd.read_parquet("data/processed/m1/demanda_diaria.parquet"); C = pd.read_parquet("data/processed/m1/calendario.parquet")


def bateria(nombre, fab):
    tf.FABRICAS[nombre] = fab
    f, n = [], nombre
    def prueba(k, fn, *a):
        try: fn(*a)
        except BaseException as e: f.append(f"{k} ({type(e).__name__})")
    for fin, o in tf.CASOS:
        prueba(f"perturbación {o}", tf.test_alterar_datos_posteriores_al_origen_no_cambia_el_pronostico, n, fin, o, tf.por_mil, S, C)
    prueba("control", tf.test_control_alterar_datos_anteriores_al_origen_si_cambia_el_pronostico, n, S, C)
    prueba("otros orígenes", tf.test_el_pronostico_de_un_origen_no_depende_de_los_demas_origenes, n, S, C)
    for i in (0, 3, 6):
        prueba(f"truncar {i}", tf.test_truncar_o_alargar_la_serie_no_cambia_el_pronostico, n, *tf.CASOS[i], tf.truncada, S, C)
    for d in (3, 35): prueba(f"huecos {d}", tf.test_con_dias_sin_registro_junto_al_origen_tampoco_entra_el_futuro, n, d, S, C)
    for x in (tf.antes_del_inicio, tf.entre_train_y_la_ventana):
        prueba(x.__name__, tf.test_ni_lo_anterior_al_inicio_ni_lo_posterior_al_train_entran_en_los_parametros, n, x, S, C)
    prueba("regla 0.9", tf.test_regla_0_9_las_vacaciones_aun_no_fijadas_no_cambian_el_pronostico, n, S, C)
    prueba("reajustar", tf.test_reajustar_el_mismo_objeto_equivale_a_uno_nuevo, n, S, C)
    mp = pytest.MonkeyPatch()
    def disco():
        def no(*a, **k): raise AssertionError("disco")
        for x in ("read_parquet", "read_csv"): mp.setattr(pd, x, no)
        mp.setattr("builtins.open", no)
        try: tf.directo(fab(P.fin_entrenamiento), S, C, P.origenes_prueba[0])
        finally: mp.undo()
    prueba("disco", disco)
    del tf.FABRICAS[nombre]
    return f


for c in (rd.RedM1, CacheGlobalConFuga, AdaptaConLos60DiasRecientes, MiraSoloEnOtrosOrigenes, LeeElDiscoPorOtraVia, VacacionesDelFuturoSoloEnTrain, EpocasElegidasConValidacionEnFinal, SinCorteDelDiaDeFin):
    f = bateria(c.__name__, lambda fin: c(*ARGS(fin)))
    print(f"{'ESCAPA   ' if not f else 'detectado'} {c.__name__}: {f[:3]} {'(control honesto)' if c is rd.RedM1 else ''}", flush=True)
