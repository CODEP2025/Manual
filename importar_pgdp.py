
import csv
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from guia.models import Eixo, Procedimento

STATUS_CHOICES = {"Publicado": "P", "Rascunho": "D", "Arquivado": "A"}

class Command(BaseCommand):
    help = "Importa Eixos e Procedimentos a partir de CSVs (eixos_csv, procedimentos_csv)."

    def add_arguments(self, parser):
        parser.add_argument("--eixos", dest="eixos_csv", help="Caminho do CSV de eixos", required=False)
        parser.add_argument("--procedimentos", dest="procedimentos_csv", help="Caminho do CSV de procedimentos", required=False)

    @transaction.atomic
    def handle(self, *args, **options):
        eixos_csv = options.get("eixos_csv")
        procedimentos_csv = options.get("procedimentos_csv")

        if eixos_csv:
            self.stdout.write(self.style.MIGRATE_HEADING("Importando EIXOS…"))
            with open(eixos_csv, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    nome = row["nome"].strip()
                    slug = (row.get("slug") or slugify(nome)).strip()
                    ordem = int(row.get("ordem") or 0)
                    ativo = str(row.get("ativo", "True")).strip().lower() in ("1","true","t","sim","yes","y")
                    eixo, created = Eixo.objects.update_or_create(
                        slug=slug,
                        defaults={"nome": nome, "ordem": ordem, "ativo": ativo},
                    )
                    self.stdout.write(f"{'Criado' if created else 'Atualizado'}: {eixo.nome}")

        if procedimentos_csv:
            self.stdout.write(self.style.MIGRATE_HEADING("Importando PROCEDIMENTOS…"))
            with open(procedimentos_csv, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    eixo_slug = row["eixo_slug"].strip()
                    try:
                        eixo = Eixo.objects.get(slug=eixo_slug)
                    except Eixo.DoesNotExist:
                        raise CommandError(f"Eixo com slug '{eixo_slug}' não encontrado. Importe os eixos primeiro.")
                    titulo = row["titulo"].strip()
                    slug = (row.get("slug") or slugify(titulo)).strip()
                    o_que_e = row.get("o_que_e","").strip()
                    quem = row.get("quem_tem_direito","").strip()
                    base = row.get("base_legal_html","").strip()
                    obs = row.get("observacoes_html","").strip()
                    link_sei = row.get("link_sei","").strip()
                    status_label = row.get("status_publicacao","Publicado").strip()
                    status = STATUS_CHOICES.get(status_label, "P")
                    ordem = int(row.get("ordem") or 0)

                    proc, created = Procedimento.objects.update_or_create(
                        slug=slug,
                        defaults={
                            "eixo": eixo,
                            "titulo": titulo,
                            "o_que_e": o_que_e,
                            "quem_tem_direito": quem,
                            "base_legal_html": base,
                            "observacoes_html": obs,
                            "link_sei": link_sei,
                            "status_publicacao": status,
                            "ordem": ordem,
                        },
                    )
                    self.stdout.write(f"{'Criado' if created else 'Atualizado'}: {proc.titulo}")
        self.stdout.write(self.style.SUCCESS("Importação concluída."))
