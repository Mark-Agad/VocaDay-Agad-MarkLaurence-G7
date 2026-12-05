import html
import re
from urllib.parse import quote

import requests

API_URL = 'https://api.dictionaryapi.dev/api/v2/entries/en/'
WIKTIONARY_URL = 'https://en.wiktionary.org/api/rest_v1/page/definition/'
HEADERS = {'User-Agent': 'VocaDay/1.0 (https://vocaday-agad-marklaurence-g7.onrender.com)'}


class WordNotFound(Exception):
    """The API has no definition for this word."""


class DictionaryUnavailable(Exception):
    """The API could not be reached or returned an error."""


def _strip_html(text):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', text or ''))).strip()


def _lookup_wiktionary(word):
    """Fallback English dictionary lookup via Wikimedia's free REST API."""
    try:
        response = requests.get(WIKTIONARY_URL + quote(word), headers=HEADERS, timeout=8)
    except requests.RequestException:
        raise DictionaryUnavailable()

    if response.status_code == 404:
        raise WordNotFound()
    if response.status_code != 200:
        raise DictionaryUnavailable()

    try:
        data = response.json()
    except ValueError:
        raise DictionaryUnavailable()

    en_entries = data.get('en') if isinstance(data, dict) else None
    if not isinstance(en_entries, list) or not en_entries:
        raise WordNotFound()

    meanings = []
    for entry in en_entries:
        if not isinstance(entry, dict):
            continue
        definitions = []
        for d in entry.get('definitions') or []:
            if not isinstance(d, dict):
                continue
            def_text = _strip_html(d.get('definition'))
            if not def_text:
                continue
            ex_list = d.get('parsedExamples') or d.get('examples') or []
            example = ''
            if ex_list:
                first_ex = ex_list[0]
                example = _strip_html(
                    first_ex.get('example') if isinstance(first_ex, dict) else first_ex
                )
            definitions.append({'definition': def_text, 'example': example})
        if definitions:
            meanings.append({
                'part_of_speech': (entry.get('partOfSpeech') or '').lower(),
                'definitions': definitions[:6],
            })

    if not meanings:
        raise WordNotFound()

    return {
        'word': word,
        'phonetic': '',
        'audio': '',
        'meanings': meanings,
    }


def lookup_word(word):
    try:
        response = requests.get(API_URL + quote(word), headers=HEADERS, timeout=8)
    except requests.RequestException:
        return _lookup_wiktionary(word)

    if response.status_code == 404:
        raise WordNotFound()
    if response.status_code != 200:
        # Render's shared IP can be rate-limited (429/403/5xx): fall back seamlessly
        return _lookup_wiktionary(word)

    try:
        entries = response.json()
    except ValueError:
        return _lookup_wiktionary(word)

    # Guard against unexpected API shapes
    if not isinstance(entries, list):
        return _lookup_wiktionary(word)
    entries = [e for e in entries if isinstance(e, dict)]
    if not entries:
        raise WordNotFound()

    phonetic = ''
    audio = ''
    meanings = []

    for entry in entries:
        if not phonetic:
            phonetic = entry.get('phonetic') or ''
        for item in entry.get('phonetics') or []:
            if not isinstance(item, dict):
                continue
            if not phonetic and item.get('text'):
                phonetic = item['text']
            if not audio and item.get('audio'):
                audio = item['audio']
        for meaning in entry.get('meanings') or []:
            if not isinstance(meaning, dict):
                continue
            definitions = []
            for d in meaning.get('definitions') or []:
                if not isinstance(d, dict):
                    continue
                definitions.append({
                    'definition': d.get('definition') or '',
                    'example': d.get('example') or '',
                })
            meanings.append({
                'part_of_speech': meaning.get('partOfSpeech') or '',
                'definitions': definitions,
            })

    if audio.startswith('//'):
        audio = 'https:' + audio

    return {
        'word': entries[0].get('word') or word,
        'phonetic': phonetic,
        'audio': audio,
        'meanings': meanings,
    }