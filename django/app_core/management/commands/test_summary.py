# app_core/management/commands/test_summary.py
import sys
import unittest
from django.core.management.base import BaseCommand
from django.test.runner import DiscoverRunner


class Command(BaseCommand):
    help = "Roda a suíte de testes inteira e imprime um resumo: total / pass / fail / skipped."

    def add_arguments(self, parser):
        # NÃO registrar --verbosity (o BaseCommand já registra)
        parser.add_argument(
            "test_labels",
            nargs="*",
            help="(Opcional) labels de testes para passar ao test runner (ex: app_name). Se vazio, roda todos os testes.",
        )

    def handle(self, *args, **options):
        labels = options.get("test_labels") or None
        verbosity = options.get("verbosity", 1)  # usar o --verbosity já fornecido pelo BaseCommand

        self.stdout.write(self.style.MIGRATE_HEADING("Inicializando ambiente de testes..."))

        test_runner = DiscoverRunner(verbosity=verbosity, interactive=False)
        test_runner.setup_test_environment()
        old_config = test_runner.setup_databases()

        try:
            suite = test_runner.build_suite(test_labels=labels)
            if suite.countTestCases() == 0:
                self.stdout.write(self.style.WARNING("Nenhum teste encontrado (suíte vazia)."))
                return

            self.stdout.write(self.style.NOTICE(f"Total de testes descobertos: {suite.countTestCases()}"))
            runner = unittest.TextTestRunner(verbosity=verbosity)
            result = runner.run(suite)

            total = result.testsRun
            failures = len(result.failures) + len(result.errors)
            skipped = len(getattr(result, "skipped", []))
            expected_failures = len(getattr(result, "expectedFailures", []))
            unexpected_successes = len(getattr(result, "unexpectedSuccesses", []))
            passed = total - failures - skipped - expected_failures - unexpected_successes

            self.stdout.write(self.style.SUCCESS("=== Resumo dos testes ==="))
            self.stdout.write(f"Total ...........: {total}")
            self.stdout.write(f"Passaram ........: {passed}")
            self.stdout.write(f"Falharam ........: {failures}")
            self.stdout.write(f"Pulados (skipped): {skipped}")
            if expected_failures:
                self.stdout.write(f"Expected failures: {expected_failures}")
            if unexpected_successes:
                self.stdout.write(f"Unexpected succ.: {unexpected_successes}")

            if failures:
                self.stdout.write(self.style.ERROR("Alguns testes falharam."))
                # para CI: sair com código 1
                sys.exit(1)
            else:
                self.stdout.write(self.style.SUCCESS("Todos os testes passaram."))
                sys.exit(0)
        finally:
            test_runner.teardown_databases(old_config)
            test_runner.teardown_test_environment()
