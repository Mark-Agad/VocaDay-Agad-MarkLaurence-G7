from unittest.mock import patch

from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from .models import Word, SavedWord, SearchLog
from .services import WordNotFound, DictionaryUnavailable

FAKE_RESULT = {
    'word': 'happy',
    'phonetic': '/ˈhæpi/',
    'audio': '',
    'meanings': [
        {'part_of_speech': 'adjective',
         'definitions': [{'definition': 'Feeling joy.', 'example': 'She is happy.'}]},
        {'part_of_speech': 'noun',
         'definitions': [{'definition': 'A happy state.', 'example': ''}]},
    ],
}


def messages_of(response):
    return [str(m) for m in get_messages(response.wsgi_request)]


class VocabularyTestBase(TestCase):
    def setUp(self):
        self.member = User.objects.create_user(
            username='member1', email='m1@example.com', password='Test2026!x')
        self.other = User.objects.create_user(
            username='member2', email='m2@example.com', password='Test2026!x')
        self.admin = User.objects.create_user(
            username='admin1', email='a1@example.com', password='Admin2026!x',
            role=User.ADMIN)
        self.client.login(username='member1', password='Test2026!x')

    def make_word(self, text='happy'):
        return Word.objects.create(
            word_text=text, definition='Feeling joy.',
            meanings=FAKE_RESULT['meanings'])


class SearchTests(VocabularyTestBase):
    @patch('vocabulary.views.lookup_word', return_value=FAKE_RESULT)
    def test_valid_search_stores_word_and_logs_once(self, mock_lookup):
        response = self.client.post(reverse('vocabulary:search'), {'word': ' Happy '})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Word.objects.filter(word_text='happy').count(), 1)
        self.assertEqual(SearchLog.objects.filter(user=self.member).count(), 1)
        self.assertEqual(Word.objects.get().meanings, FAKE_RESULT['meanings'])

    @patch('vocabulary.views.lookup_word', return_value=FAKE_RESULT)
    def test_invalid_word_is_rejected(self, mock_lookup):
        response = self.client.post(reverse('vocabulary:search'), {'word': 'abc123'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('Please enter a valid word.', messages_of(response))
        mock_lookup.assert_not_called()
        self.assertEqual(Word.objects.count(), 0)
        self.assertEqual(SearchLog.objects.count(), 0)

    @patch('vocabulary.views.lookup_word', side_effect=WordNotFound())
    def test_word_not_found_saves_and_logs_nothing(self, mock_lookup):
        response = self.client.post(reverse('vocabulary:search'), {'word': 'zzzzqq'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Word.objects.count(), 0)
        self.assertEqual(SearchLog.objects.count(), 0)

    @patch('vocabulary.views.lookup_word', side_effect=DictionaryUnavailable())
    def test_api_unreachable_shows_friendly_message(self, mock_lookup):
        response = self.client.post(reverse('vocabulary:search'), {'word': 'happy'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any('unreachable' in m for m in messages_of(response)))
        self.assertEqual(SearchLog.objects.count(), 0)

    @patch('vocabulary.views.lookup_word', return_value=FAKE_RESULT)
    def test_get_search_never_writes_to_database(self, mock_lookup):
        response = self.client.get(reverse('vocabulary:search'), {'word': 'happy'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Word.objects.count(), 0)
        self.assertEqual(SearchLog.objects.count(), 0)

    def test_search_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('vocabulary:search'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)


class SaveWordTests(VocabularyTestBase):
    def test_member_can_save_a_searched_word(self):
        word = self.make_word()
        SearchLog.objects.create(user=self.member, word=word)
        response = self.client.post(reverse('vocabulary:save_word'), {'word': 'happy'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(SavedWord.objects.filter(user=self.member, word=word).exists())

    def test_duplicate_save_is_rejected(self):
        word = self.make_word()
        SearchLog.objects.create(user=self.member, word=word)
        SavedWord.objects.create(user=self.member, word=word)
        response = self.client.post(reverse('vocabulary:save_word'), {'word': 'happy'})
        self.assertEqual(SavedWord.objects.filter(user=self.member).count(), 1)
        self.assertTrue(any('already' in m for m in messages_of(response)))

    def test_save_blocked_without_prior_search(self):
        self.make_word()
        response = self.client.post(reverse('vocabulary:save_word'), {'word': 'happy'})
        self.assertEqual(SavedWord.objects.count(), 0)
        self.assertIn('Search for the word first before saving it.', messages_of(response))

    def test_save_requires_post(self):
        response = self.client.get(reverse('vocabulary:save_word'))
        self.assertEqual(response.status_code, 405)


class RemoveAndMyWordsTests(VocabularyTestBase):
    def test_remove_requires_post(self):
        saved = SavedWord.objects.create(user=self.member, word=self.make_word())
        response = self.client.get(reverse('vocabulary:remove_word', args=[saved.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(SavedWord.objects.filter(pk=saved.pk).exists())

    def test_member_can_remove_own_word_and_logs_are_kept(self):
        word = self.make_word()
        SearchLog.objects.create(user=self.member, word=word)
        saved = SavedWord.objects.create(user=self.member, word=word)
        self.client.post(reverse('vocabulary:remove_word', args=[saved.pk]))
        self.assertFalse(SavedWord.objects.filter(pk=saved.pk).exists())
        self.assertEqual(SearchLog.objects.count(), 1)

    def test_user_cannot_remove_another_users_saved_word(self):
        saved = SavedWord.objects.create(user=self.member, word=self.make_word())
        self.client.logout()
        self.client.login(username='member2', password='Test2026!x')
        response = self.client.post(reverse('vocabulary:remove_word', args=[saved.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(SavedWord.objects.filter(pk=saved.pk).exists())

    def test_my_words_shows_only_own_words_and_all_meanings(self):
        SavedWord.objects.create(user=self.member, word=self.make_word('happy'))
        SavedWord.objects.create(user=self.other, word=self.make_word('secret'))
        response = self.client.get(reverse('vocabulary:my_words'))
        self.assertContains(response, 'happy')
        self.assertContains(response, 'A happy state.')
        self.assertNotContains(response, 'secret')

    def test_admin_is_blocked_from_member_pages(self):
        self.client.logout()
        self.client.login(username='admin1', password='Admin2026!x')
        for name in ('vocabulary:search', 'vocabulary:my_words'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)