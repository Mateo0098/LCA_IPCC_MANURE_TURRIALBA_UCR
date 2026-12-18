"""Decisiones M3 aprobadas, acotadas a sus fuentes por SHA-256."""
import hashlib
import json
from pathlib import Path


DECISIONS_PATH = Path(__file__).resolve().parents[1] / "Academic_documents/correcciones_documentales_m3.json"


def decisions():
    return json.loads(DECISIONS_PATH.read_text(encoding="utf-8"))


def gravimetric_eligibility(source, path):
    """Devuelve la excepción aprobada, sin extrapolarla a otras fuentes."""
    if source["jornada"] != "M3":
        return None
    rule = decisions()["gravimetria"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != rule["sha256_original"]:
        raise ValueError("La decisión gravimétrica M3 requiere la fuente aprobada por SHA-256")
    return rule


def apply_lasa_revision(records, path):
    data = decisions()
    rule = data["lasa"]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest not in {rule["sha256_original"], rule["sha256_revision"]}:
        raise ValueError("Fuente LASA distinta de las versiones verificadas")
    expected = [value for sample in rule["valores_por_muestra"] for value in sample]
    if len(records) != 9 or [r["valor"] for r in records] != expected:
        raise ValueError("Las nueve mediciones LASA no coinciden con la revisión aprobada")
    identities = [(int(r["repeticion_muestra"]), int(r["replica_analitica"]), r["unidad"]) for r in records]
    if identities != [(sample, replica, rule["unidad"]) for sample in (1, 2, 3) for replica in (1, 2, 3)]:
        raise ValueError("Identidades o unidades LASA distintas de la revisión aprobada")
    for row in records:
        sample = int(row["repeticion_muestra"])
        row["id_reporte_laboratorio_original"] = rule["id_original"]
        row["id_reporte_laboratorio"] = rule["id_revisado"]
        row["fecha_revision_documental"] = rule["fecha_comunicacion"]
        row["fuente_correccion_documental"] = "Academic_documents/correcciones_documentales_m3.json"
        row["sha256_revision_documental"] = rule["sha256_revision"]
        row["mediana_original"] = row["mediana_reportada"]
        row["bandera_calidad_original"] = row["bandera_calidad"]
        if sample == 2:
            row["incertidumbre"] = rule["incertidumbre_B"]
        if sample == 3:
            row["mediana_reportada"] = rule["mediana_C"]
        resolved = {"incertidumbre_incompleta", "mediana_reportada_discrepante"}
        row["bandera_calidad"] = " | ".join(
            flag for flag in row["bandera_calidad"].split(" | ") if flag and flag not in resolved
        )
    return records
