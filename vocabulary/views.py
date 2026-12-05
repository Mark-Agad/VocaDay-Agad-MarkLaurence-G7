from urllib.parse import quote

from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User
from .forms import SearchForm
from .models import Word, SavedWord, SearchLog
from .services import lookup_word, WordNotFound, DictionaryUnavailable

UNAVAILABLE_MSG = 'The dictionary service is unreachable right now. Please try again later.'


def _clip(value, field_name):
    """Trim a value so it never exceeds the model field's max_length."""
    return (value or '')[:Word._meta.get_field(field_name).max_length]


def _clean_meanings(meanings):
    """Keep every meaning/definition from the API in a compact, storable form."""
    cleaned = []
    for m in meanings:
        defs = [
            {'definition': d['definition'], 'example': d['example']}
            for d in m['definitions'] if d['definition']
        ]
        if defs:
            cleaned.append({'part_of_speech': m['part_of_speech'], 'definitions': defs})
    return cleaned


def _word_to_result(word_obj):
    """Convert a stored Word row into the dictionary shape expected by search.html."""
    meanings = word_obj.meanings or [{
        'part_of_speech': word_obj.part_of_speech,
        'definitions': [{
            'definition': word_obj.definition,
            'example': word_obj.example_sentence,
        }],
    }]
    return {
        'word': word_obj.word_text,
        'phonetic': word_obj.phonetic,
        'audio': word_obj.audio_url,
        'meanings': meanings,
    }


def store_word(word, result):
    """Save the word once in the Word table (BR-11), with all its meanings."""
    first_meaning = result['meanings'][0] if result['meanings'] else {}
    definitions = first_meaning.get('definitions', [])
    first_def = definitions[0] if definitions else {}
    meanings = _clean_meanings(result['meanings'])

    audio = result['audio'] or ''
    if len(audio) > Word._meta.get_field('audio_url').max_length:
        audio = ''

    word_obj, created = Word.objects.get_or_create(
        word_text=word,
        defaults={
            'phonetic': _clip(result['phonetic'], 'phonetic'),
            'part_of_speech': _clip(first_meaning.get('part_of_speech', ''), 'part_of_speech'),
            'definition': first_def.get('definition') or 'No definition available.',
            'example_sentence': first_def.get('example') or '',
            'audio_url': audio,
            'meanings': meanings,
        },
    )
    # Words stored before this fix have no meanings yet: fill them in on the next search
    if not created and not word_obj.meanings and meanings:
        word_obj.meanings = meanings
        word_obj.save(update_fields=['meanings'])
    return word_obj


@role_required(User.MEMBER)
def search_view(request):
    result = None
    searched_word = None
    is_saved = False
    can_save = False

    if request.method == 'POST':
        form = SearchForm(request.POST)
        if form.is_valid():
            word = form.cleaned_data['word']
            try:
                api_result = lookup_word(word)
            except WordNotFound:
                messages.error(request, f'No definition found for "{word}".')
            except DictionaryUnavailable:
                messages.error(request, UNAVAILABLE_MSG)
            else:
                # Store the word and log the search together or not at all
                with transaction.atomic():
                    word_obj = store_word(word, api_result)
                    SearchLog.objects.create(user=request.user, word=word_obj)
                # Redirect after POST so a refresh does not log the search again
                return redirect(f"{reverse('vocabulary:search')}?word={quote(word)}")
        else:
            messages.error(request, 'Please enter a valid word.')
    else:
        # GET only displays a result; it never writes to the database
        form = SearchForm(request.GET or None)
        if form.is_bound:
            if form.is_valid():
                word = form.cleaned_data['word']
                word_obj = Word.objects.filter(word_text=word).first()
                if word_obj:
                    # Serve already-stored words directly without a second API call
                    result = _word_to_result(word_obj)
                    searched_word = word
                    is_saved = SavedWord.objects.filter(
                        user=request.user, word=word_obj
                    ).exists()
                    can_save = SearchLog.objects.filter(
                        user=request.user, word=word_obj
                    ).exists()
                else:
                    try:
                        result = lookup_word(word)
                    except WordNotFound:
                        messages.error(request, f'No definition found for "{word}".')
                    except DictionaryUnavailable:
                        messages.error(request, UNAVAILABLE_MSG)
                    else:
                        searched_word = word
            else:
                messages.error(request, 'Please enter a valid word.')

    return render(request, 'vocabulary/search.html', {
        'form': form,
        'result': result,
        'searched_word': searched_word,
        'is_saved': is_saved,
        'can_save': can_save,
    })


@role_required(User.MEMBER)
@require_POST
def save_word_view(request):
    form = SearchForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Please enter a valid word.')
        return redirect('vocabulary:search')
    word_text = form.cleaned_data['word']

    word_obj = Word.objects.filter(word_text=word_text).first()
    has_searched = word_obj is not None and SearchLog.objects.filter(
        user=request.user, word=word_obj
    ).exists()
    if not has_searched:
        messages.error(request, 'Search for the word first before saving it.')
        return redirect('vocabulary:search')

    saved, created = SavedWord.objects.get_or_create(
        user=request.user, word=word_obj
    )
    if created:
        messages.success(request, f'"{word_text}" was saved to your list.')
    else:
        messages.error(request, f'"{word_text}" is already in your saved words.')

    return redirect(f"{reverse('vocabulary:search')}?word={quote(word_text)}")


@role_required(User.MEMBER)
def my_words_view(request):
    saved_words = SavedWord.objects.filter(user=request.user).select_related('word')
    return render(request, 'vocabulary/my_words.html', {'saved_words': saved_words})


@role_required(User.MEMBER)
@require_POST
def remove_word_view(request, pk):
    saved = get_object_or_404(SavedWord, pk=pk, user=request.user)
    word_text = saved.word.word_text
    saved.delete()
    messages.success(request, f'"{word_text}" was removed from your saved words.')
    return redirect('vocabulary:my_words')