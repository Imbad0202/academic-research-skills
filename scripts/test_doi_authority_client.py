"""Offline full-DOI authority tests using documented response shapes."""
from __future__ import annotations

import io
import json
import urllib.error
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts.doi_authority_client import DoiAuthorityClient, DoiAuthorityUnavailable, DoiMetadata

_FIXTURES = Path(__file__).parent / "fixtures" / "transport_bodies" / "doi_authority"
_ZENODO = "10.5281/zenodo.3509134"
_INVENTED = "10.5281/zenodo.1232-invented-suffix"
_JALC = "10.5555/jalc-fixture"


class _Response(io.BytesIO):
    status = 200
    headers: dict[str, str] = {}

    def __init__(self, url, body):
        super().__init__(body)
        self.url = url

    def geturl(self):
        return self.url


def _respond(client, body):
    return patch.object(client, "_open", side_effect=lambda req, **_: _Response(req.full_url, body))


@pytest.mark.parametrize(("doi", "fixture", "agency"), [
    (_ZENODO, "registered.json", "DataCite"),
    (_INVENTED, "not_registered.json", None),
])
def test_registration_requires_the_full_doi(doi, fixture, agency):
    client = DoiAuthorityClient()
    with _respond(client, (_FIXTURES / fixture).read_bytes()) as opener:
        assert client.registration_agency(doi) == agency
    request = opener.call_args.args[0]
    assert request.full_url == "https://doi.org/doiRA/" + doi.replace("/", "%2F")


@pytest.mark.parametrize("body", [
    b"<html>proxy error</html>",
    b"[]",
    b'[{"DOI":"10.5281","RA":"DataCite"}]',
    b'[{"DOI":"10.5281/zenodo.other","status":"DOI does not exist"}]',
    b'[{"DOI":"10.5281/zenodo.3509134","status":"Unknown"}]',
    b'[{"DOI":"10.5281/zenodo.3509134","status":"DOI does not exist","RA":"DataCite"}]',
])
def test_unusable_registration_responses_raise(body):
    client = DoiAuthorityClient()
    with _respond(client, body), pytest.raises(DoiAuthorityUnavailable):
        client.registration_agency(_ZENODO)


@pytest.mark.parametrize("failure", [TimeoutError(), 404, 503])
def test_transport_failures_are_not_full_doi_negatives(failure):
    client = DoiAuthorityClient()

    def fail(req, **_):
        if isinstance(failure, int):
            raise urllib.error.HTTPError(req.full_url, failure, "test", {}, None)
        raise failure

    with patch.object(client, "_open", side_effect=fail), pytest.raises(DoiAuthorityUnavailable):
        client.registration_agency(_ZENODO)


@pytest.mark.parametrize(("doi", "agency", "url", "expected"), [
    (_ZENODO, "DataCite", "https://api.datacite.org/dois/10.5281%2Fzenodo.3509134",
     DoiMetadata(("A Study of Linked Records", "A Study of Linked Records: A Replication Dataset",
                  "Etude des notices liées"), ("Fixture",))),
    (_JALC, "JaLC", "https://api.japanlinkcenter.org/v2/dois/10.5555%2Fjalc-fixture",
     DoiMetadata(("研究資料", "Research Records", "Research Records: A Replication Study"),
                 ("山田", "Yamada"))),
])
def test_agency_metadata_preserves_titles_and_first_author(doi, agency, url, expected):
    client = DoiAuthorityClient()
    body = (_FIXTURES / f"{agency.casefold()}.json").read_bytes()
    with _respond(client, body) as opener:
        assert client.metadata(doi, agency) == expected
    assert opener.call_args.args[0].full_url == url


def test_metadata_from_a_different_record_is_unusable():
    client = DoiAuthorityClient()
    body = json.loads((_FIXTURES / "datacite.json").read_bytes())
    body["data"]["attributes"]["doi"] = _INVENTED
    with _respond(client, json.dumps(body).encode()):
        assert client.metadata(_ZENODO, "DataCite") is None


def test_metadata_404_does_not_refute_registration():
    client = DoiAuthorityClient()

    def miss(req, **_):
        raise urllib.error.HTTPError(req.full_url, 404, "test", {}, None)

    with patch.object(client, "_open", side_effect=miss):
        assert client.metadata(_ZENODO, "DataCite") is None
