from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings

from businesses.models import Business, Domain, canonical_hostname


class DomainIntegrityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.travel = Business.objects.create(
            slug="travel", public_name="Travel", is_active=True
        )
        cls.tech = Business.objects.create(
            slug="tech", public_name="Tech", is_active=True
        )

    def test_hostname_is_canonicalized_on_save(self):
        domain = Domain.objects.create(
            business=self.travel, hostname="  RV.Example.COM.  ", is_primary=True
        )
        domain.refresh_from_db()
        self.assertEqual(domain.hostname, "rv.example.com")

    def test_rejects_invalid_dns_hostname_forms(self):
        for value in [
            "https://example.com", "example.com/path", "example.com:8000",
            "*.example.com", "foo_bar.example.com", "-foo.example.com",
            "foo-.example.com", "foo..example.com", "",
            "a" * 64 + ".example.com",
        ]:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                canonical_hostname(value)

    def test_duplicate_host_case_insensitive_validation(self):
        first = Domain.objects.create(
            business=self.travel, hostname="www.example.com"
        )
        self.assertEqual(first.hostname, "www.example.com")
        other = Domain(business=self.tech, hostname="WWW.EXAMPLE.COM.")
        with self.assertRaises(ValidationError):
            other.full_clean()

    def test_duplicate_host_is_rejected_at_database_level(self):
        Domain.objects.create(business=self.travel, hostname="www.example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            # QuerySet bulk_create bypasses model.save(), testing database constraint.
            Domain.objects.bulk_create([
                Domain(business=self.tech, hostname="WWW.EXAMPLE.COM")
            ])

    def test_only_one_primary_domain_per_business(self):
        Domain.objects.create(
            business=self.travel, hostname="one.example.com", is_primary=True
        )
        duplicate = Domain(
            business=self.travel, hostname="two.example.com", is_primary=True
        )
        with self.assertRaises(ValidationError):
            duplicate.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Domain.objects.bulk_create([duplicate])
        Domain.objects.create(
            business=self.tech, hostname="tech.example.com", is_primary=True
        )

    def test_localhost_is_supported_for_review(self):
        self.assertEqual(canonical_hostname("LOCALHOST."), "localhost")
        self.assertEqual(canonical_hostname("Some.Example.Org"), "some.example.org")
