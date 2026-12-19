"""
Tests for the users app.

Fixtures (api_client, user, auth_client, ...) come from the project-level
conftest.py and need no import.

Operated by Erasong Technologies. You own this file — customize as needed.
"""

from datetime import timedelta
from unittest import mock

import pytest
from django.conf import settings
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users import sessions

REGISTER_URL = '/api/auth/register/'
LOGIN_URL = '/api/auth/login/'
ME_URL = '/api/auth/me/'
CHANGE_PASSWORD_URL = '/api/auth/change-password/'
REFRESH_URL = '/api/auth/refresh/'
LOGOUT_URL = '/api/auth/logout/'
COOKIE_NAME = settings.AUTH_SESSION['COOKIE_NAME']


@pytest.fixture
def registration_payload(test_password):
    return {
        'email': 'new@example.com',
        'first_name': 'New',
        'timezone': 'Europe/London',
        'password': test_password,
        'password_confirm': test_password,
    }


class TestRegister:
    def test_signs_the_person_in(self, api_client, registration_payload, db):
        response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_201_CREATED
        assert 'access' in response.data
        assert 'refresh' not in response.data
        assert COOKIE_NAME in response.cookies

    def test_creates_the_user(self, api_client, registration_payload, django_user_model, db):
        api_client.post(REGISTER_URL, registration_payload)

        assert django_user_model.objects.filter(email='new@example.com').exists()

    def test_rejects_mismatched_passwords(self, api_client, registration_payload, db):
        registration_payload['password_confirm'] = 'SomethingElse123!'

        response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'password_confirm' in response.data

    def test_rejects_duplicate_email(self, api_client, registration_payload, user, db):
        registration_payload['email'] = user.email

        response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data


class TestLogin:
    def test_signs_in_with_valid_credentials(self, api_client, user, test_password):
        response = api_client.post(
            LOGIN_URL, {'email': user.email, 'password': test_password}
        )

        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' not in response.data
        assert COOKIE_NAME in response.cookies

    def test_rejects_a_wrong_password(self, api_client, user):
        response = api_client.post(
            LOGIN_URL, {'email': user.email, 'password': 'WrongPassword123!'}
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_rejects_an_unknown_email(self, api_client, db, test_password):
        response = api_client.post(
            LOGIN_URL, {'email': 'nobody@example.com', 'password': test_password}
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestMe:
    def test_returns_the_current_user(self, auth_client, user):
        response = auth_client.get(ME_URL)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['email'] == user.email

    def test_requires_authentication(self, api_client, db):
        response = api_client.get(ME_URL)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_updates_the_profile(self, auth_client, user):
        response = auth_client.patch(ME_URL, {'first_name': 'Renamed'})

        assert response.status_code == status.HTTP_200_OK
        assert response.data['first_name'] == 'Renamed'
        user.refresh_from_db()
        assert user.first_name == 'Renamed'

    def test_does_not_allow_changing_email(self, auth_client, user):
        original = user.email

        auth_client.patch(ME_URL, {'email': 'hacked@example.com'})

        user.refresh_from_db()
        assert user.email == original


class TestChangePassword:
    def test_changes_the_password(self, auth_client, user, test_password):
        response = auth_client.post(
            CHANGE_PASSWORD_URL,
            {'old_password': test_password, 'new_password': 'BrandNewPass456!'},
        )

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.check_password('BrandNewPass456!')

    def test_rejects_a_wrong_old_password(self, auth_client, user, test_password):
        response = auth_client.post(
            CHANGE_PASSWORD_URL,
            {'old_password': 'NotMyPassword1!', 'new_password': 'BrandNewPass456!'},
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        user.refresh_from_db()
        assert user.check_password(test_password)

    def test_requires_authentication(self, api_client, db, test_password):
        response = api_client.post(
            CHANGE_PASSWORD_URL,
            {'old_password': test_password, 'new_password': 'BrandNewPass456!'},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestUserModel:
    def test_str_is_the_email(self, user):
        assert str(user) == user.email

    def test_create_user_requires_an_email(self, django_user_model, db, test_password):
        with pytest.raises(ValueError):
            django_user_model.objects.create_user(email='', password=test_password)

    def test_create_superuser_sets_the_flags(self, admin_user):
        assert admin_user.is_staff
        assert admin_user.is_superuser


class TestRegisterValidation:
    def test_duplicate_email_is_reported_on_the_email_field(
        self, api_client, registration_payload, user
    ):
        registration_payload['email'] = user.email

        response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['email'] == ['That email is already registered.']

    def test_short_password_states_the_minimum_length(
        self, api_client, registration_payload, db
    ):
        registration_payload['password'] = 'Ab1!'
        registration_payload['password_confirm'] = 'Ab1!'

        response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'at least 8 characters' in str(response.data['password'])

    def test_session_cookie_is_httponly_and_lasts_seven_days(
        self, api_client, registration_payload, db
    ):
        response = api_client.post(REGISTER_URL, registration_payload)

        cookie = response.cookies[COOKIE_NAME]
        assert cookie['httponly']
        assert cookie['path'] == '/api/auth/'
        assert abs(int(cookie['max-age']) - 7 * 24 * 3600) < 5


class TestLoginDoesNotRevealAccounts:
    def test_wrong_password_and_unknown_email_get_the_same_answer(
        self, api_client, user, test_password
    ):
        wrong_password = api_client.post(
            LOGIN_URL, {'email': user.email, 'password': 'WrongPassword123!'}
        )
        unknown_email = api_client.post(
            LOGIN_URL, {'email': 'nobody@example.com', 'password': test_password}
        )

        assert wrong_password.status_code == unknown_email.status_code
        assert wrong_password.data == unknown_email.data


@pytest.fixture
def signed_in(api_client, user, test_password):
    """A client holding the session cookie from a real sign-in."""
    response = api_client.post(LOGIN_URL, {'email': user.email, 'password': test_password})
    assert response.status_code == status.HTTP_200_OK
    return api_client


class TestStayingSignedIn:
    def test_refresh_returns_a_working_access_token(self, signed_in):
        response = signed_in.post(REFRESH_URL)

        assert response.status_code == status.HTTP_200_OK
        assert 'refresh' not in response.data
        fresh = APIClient()
        fresh.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        assert fresh.get(ME_URL).status_code == status.HTTP_200_OK

    def test_refresh_without_a_cookie_is_refused(self, api_client, db):
        assert api_client.post(REFRESH_URL).status_code == status.HTTP_401_UNAUTHORIZED

    def test_a_used_refresh_token_cannot_be_used_again(self, signed_in):
        old_cookie = signed_in.cookies[COOKIE_NAME].value
        signed_in.post(REFRESH_URL)

        replay = APIClient()
        replay.cookies[COOKIE_NAME] = old_cookie

        assert replay.post(REFRESH_URL).status_code == status.HTTP_401_UNAUTHORIZED

    def test_still_signed_in_the_next_day_when_active(self, user, signed_in):
        now = sessions._now()
        with mock.patch.object(sessions, '_now', return_value=now + 23 * 3600):
            assert signed_in.post(REFRESH_URL).status_code == status.HTTP_200_OK

    def test_ends_after_twenty_four_hours_of_inactivity(self, signed_in):
        now = sessions._now()
        with mock.patch.object(sessions, '_now', return_value=now + 25 * 3600):
            response = signed_in.post(REFRESH_URL)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_renewing_does_not_extend_the_seven_day_limit(self, user):
        original = sessions.start_session(user)

        renewed = sessions.renew_session(str(original))

        assert renewed['exp'] == original['exp']

    def test_ends_after_seven_days_however_active(self, user):
        token = sessions.start_session(user)
        token.payload['exp'] = sessions._now() - 1

        with pytest.raises(Exception):
            sessions.renew_session(str(token))

    def test_a_disabled_account_cannot_renew(self, user, signed_in):
        user.is_active = False
        user.save()

        assert signed_in.post(REFRESH_URL).status_code == status.HTTP_401_UNAUTHORIZED

    def test_session_survives_without_server_memory(self, user):
        """Nothing about a session is held in the process: a new client with
        only the cookie value, as after a restart, still renews it."""
        cookie = str(sessions.start_session(user))

        restarted = APIClient()
        restarted.cookies[COOKIE_NAME] = cookie

        assert restarted.post(REFRESH_URL).status_code == status.HTTP_200_OK


class TestLogout:
    def test_ends_the_session_on_this_device(self, signed_in):
        cookie = signed_in.cookies[COOKIE_NAME].value

        response = signed_in.post(LOGOUT_URL)

        assert response.status_code == status.HTTP_200_OK
        replay = APIClient()
        replay.cookies[COOKIE_NAME] = cookie
        assert replay.post(REFRESH_URL).status_code == status.HTTP_401_UNAUTHORIZED

    def test_leaves_the_accounts_other_sessions_working(self, user, test_password):
        phone, laptop = APIClient(), APIClient()
        for device in (phone, laptop):
            device.post(LOGIN_URL, {'email': user.email, 'password': test_password})

        laptop.post(LOGOUT_URL)

        assert phone.post(REFRESH_URL).status_code == status.HTTP_200_OK

    def test_works_without_a_session(self, api_client, db):
        assert api_client.post(LOGOUT_URL).status_code == status.HTTP_200_OK


class TestChangePasswordEndsOtherSessions:
    def test_other_devices_are_signed_out_and_this_one_stays_in(
        self, user, test_password
    ):
        phone, laptop = APIClient(), APIClient()
        for device in (phone, laptop):
            device.post(LOGIN_URL, {'email': user.email, 'password': test_password})
        access = laptop.post(REFRESH_URL).data['access']
        laptop.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        response = laptop.post(
            CHANGE_PASSWORD_URL,
            {'old_password': test_password, 'new_password': 'BrandNewPass456!'},
        )

        assert response.status_code == status.HTTP_200_OK
        assert phone.post(REFRESH_URL).status_code == status.HTTP_401_UNAUTHORIZED
        assert laptop.post(REFRESH_URL).status_code == status.HTTP_200_OK


class TestRegisterNeedsOnlyEmailAndPassword:
    def test_a_name_is_optional(self, api_client, test_password, db):
        response = api_client.post(
            REGISTER_URL,
            {
                'email': 'noname@example.com',
                'timezone': 'Europe/London',
                'password': test_password,
                'password_confirm': test_password,
            },
        )

        assert response.status_code == status.HTTP_201_CREATED

    def test_a_blank_name_is_accepted(self, api_client, test_password, db):
        response = api_client.post(
            REGISTER_URL,
            {
                'email': 'blank@example.com',
                'first_name': '',
                'timezone': 'Europe/London',
                'password': test_password,
                'password_confirm': test_password,
            },
        )

        assert response.status_code == status.HTTP_201_CREATED


class TestEmailIsOneAccountWhateverTheCase:
    @pytest.mark.parametrize(
        'variant', ['TEST@example.com', 'test@EXAMPLE.COM', 'Test@Example.Com']
    )
    def test_a_differently_cased_duplicate_is_refused_not_a_500(
        self, api_client, registration_payload, user, variant
    ):
        registration_payload['email'] = variant

        response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['email'] == ['That email is already registered.']

    def test_a_race_past_validation_is_still_a_clean_error(
        self, api_client, registration_payload, user
    ):
        from apps.users.serializers import RegisterSerializer

        registration_payload['email'] = user.email
        with mock.patch.object(
            RegisterSerializer, 'validate_email', side_effect=lambda value: value
        ):
            response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['email'] == ['That email is already registered.']

    def test_the_address_is_stored_in_lower_case(
        self, api_client, registration_payload, django_user_model, db
    ):
        registration_payload['email'] = 'Mixed.Case@Example.COM'

        api_client.post(REGISTER_URL, registration_payload)

        assert django_user_model.objects.get().email == 'mixed.case@example.com'

    def test_sign_in_ignores_the_case_of_the_address(self, api_client, user, test_password):
        response = api_client.post(
            LOGIN_URL, {'email': user.email.upper(), 'password': test_password}
        )

        assert response.status_code == status.HTTP_200_OK


class TestOriginCheck:
    EVIL = {'HTTP_ORIGIN': 'https://evil.example'}
    OWN = {'HTTP_ORIGIN': 'http://localhost:5173'}

    def test_login_from_another_site_is_refused(self, api_client, user, test_password):
        response = api_client.post(
            LOGIN_URL, {'email': user.email, 'password': test_password}, **self.EVIL
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert COOKIE_NAME not in response.cookies

    def test_register_from_another_site_is_refused(
        self, api_client, registration_payload, django_user_model, db
    ):
        response = api_client.post(REGISTER_URL, registration_payload, **self.EVIL)

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert not django_user_model.objects.filter(email='new@example.com').exists()

    def test_refresh_and_logout_from_another_site_are_refused(self, signed_in):
        assert signed_in.post(REFRESH_URL, **self.EVIL).status_code == status.HTTP_403_FORBIDDEN
        assert signed_in.post(LOGOUT_URL, **self.EVIL).status_code == status.HTTP_403_FORBIDDEN
        assert signed_in.post(REFRESH_URL).status_code == status.HTTP_200_OK

    def test_a_referer_from_another_site_is_refused_when_there_is_no_origin(
        self, api_client, user, test_password
    ):
        response = api_client.post(
            LOGIN_URL,
            {'email': user.email, 'password': test_password},
            HTTP_REFERER='https://evil.example/page',
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_the_configured_front_end_is_allowed(self, api_client, user, test_password):
        response = api_client.post(
            LOGIN_URL, {'email': user.email, 'password': test_password}, **self.OWN
        )

        assert response.status_code == status.HTTP_200_OK


class TestTimezoneOnAccount:
    def test_register_saves_valid_iana_timezone(
        self, api_client, registration_payload, django_user_model, db
    ):
        registration_payload['timezone'] = 'Africa/Lagos'

        response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_201_CREATED
        assert django_user_model.objects.get(email='new@example.com').timezone == 'Africa/Lagos'

    @pytest.mark.parametrize('bad_tz', ['', '   ', 'Mars/Olympus', '+01:00', 'UTC+1'])
    def test_register_refuses_empty_or_invalid_timezone(
        self, api_client, registration_payload, db, bad_tz
    ):
        registration_payload['timezone'] = bad_tz

        response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'timezone' in response.data

    def test_register_refuses_missing_timezone(self, api_client, registration_payload, db):
        del registration_payload['timezone']

        response = api_client.post(REGISTER_URL, registration_payload)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'timezone' in response.data

    def test_me_returns_and_updates_timezone(self, auth_client, user):
        get_resp = auth_client.get(ME_URL)
        assert get_resp.status_code == status.HTTP_200_OK
        assert get_resp.data['timezone'] == 'Europe/London'

        patch_resp = auth_client.patch(ME_URL, {'timezone': 'America/New_York'})
        assert patch_resp.status_code == status.HTTP_200_OK
        assert patch_resp.data['timezone'] == 'America/New_York'
        user.refresh_from_db()
        assert user.timezone == 'America/New_York'

    @pytest.mark.parametrize('bad_tz', ['', 'Not/A_Place', '+02:00'])
    def test_me_refuses_empty_or_invalid_timezone(self, auth_client, user, bad_tz):
        response = auth_client.patch(ME_URL, {'timezone': bad_tz})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'timezone' in response.data
        user.refresh_from_db()
        assert user.timezone == 'Europe/London'


class TestNoStoreCacheHeaders:
    def test_authenticated_me_response_sets_no_store(self, auth_client):
        response = auth_client.get(ME_URL)

        assert response.status_code == status.HTTP_200_OK
        assert response['Cache-Control'] == 'no-store'

    def test_login_response_sets_no_store(self, api_client, user, test_password):
        response = api_client.post(
            LOGIN_URL, {'email': user.email, 'password': test_password}
        )

        assert response.status_code == status.HTTP_200_OK
        assert response['Cache-Control'] == 'no-store'
