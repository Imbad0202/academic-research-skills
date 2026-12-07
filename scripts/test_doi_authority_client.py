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


@pytest.mark.parametrize(("titles", "expected"), [
    ([{"title": "Main"}, {"title": "Suffix", "titleType": "Subtitle"}], ("Main",)),
    ([{"title": "Main", "lang": "en"}, {"title": "Another main", "lang": "en"},
      {"title": "Suffix", "titleType": "Subtitle", "lang": "en"}], ("Main", "Another main")),
    ([{"title": "Main", "lang": "en"},
      {"title": "Suffix one", "titleType": "Subtitle", "lang": "en"},
      {"title": "Suffix two", "titleType": "Subtitle", "lang": "en"}], ("Main",)),
    ([{"title": "Main"},
      {"title": "Alternate", "titleType": "AlternativeTitle", "lang": "en"},
      {"title": "Suffix", "titleType": "Subtitle", "lang": "en"}], ("Main", "Alternate")),
    ([{"title": "Main", "lang": "en"},
      {"title": "Titre", "lang": "fr"},
      {"title": "Suffix", "titleType": "Subtitle", "lang": "en"},
      {"title": "Sous-titre", "titleType": "Subtitle", "lang": "fr"}],
     ("Main", "Main: Suffix", "Titre", "Titre: Sous-titre")),
])
def test_datacite_combines_only_unambiguous_subtitles(titles, expected):
    client = DoiAuthorityClient()
    body = json.loads((_FIXTURES / "datacite.json").read_bytes())
    body["data"]["attributes"]["titles"] = titles
    with _respond(client, json.dumps(body).encode()):
        assert client.metadata(_ZENODO, "DataCite") == DoiMetadata(expected, ("Fixture",))


def test_datacite_caps_title_candidates():
    client = DoiAuthorityClient()
    body = json.loads((_FIXTURES / "datacite.json").read_bytes())
    body["data"]["attributes"]["titles"].extend(
        {"title": f"Alternate title {i}"} for i in range(100)
    )
    with _respond(client, json.dumps(body).encode()):
        metadata = client.metadata(_ZENODO, "DataCite")
    assert metadata is not None
    assert len(metadata.titles) == 16
    assert metadata.titles[:2] == ("A Study of Linked Records",
                                   "A Study of Linked Records: A Replication Dataset")


@pytest.mark.parametrize("http_error", [False, True], ids=["response", "http-error"])
@pytest.mark.parametrize("host", ["api.datacite.org", "doi.org", "example.invalid"])
def test_metadata_transport_requires_final_url_on_queried_host(host, http_error):
    url = f"https://{host}/canonical-path"
    client = DoiAuthorityClient()
    with patch("urllib.request.build_opener") as build_opener:
        opener = build_opener.return_value
        if http_error:
            opener.open.side_effect = urllib.error.HTTPError(url, 404, "test", {}, None)
        else:
            opener.open.return_value = _Response(url, (_FIXTURES / "datacite.json").read_bytes())

        if host != "api.datacite.org":
            with pytest.raises(DoiAuthorityUnavailable, match="URL"):
                client.metadata(_ZENODO, "DataCite")
        elif http_error:
            assert client.metadata(_ZENODO, "DataCite") is None
        else:
            assert client.metadata(_ZENODO, "DataCite") is not None
        opener.open.assert_called_once()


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
