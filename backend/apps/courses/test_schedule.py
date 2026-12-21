from datetime import date, datetime, timezone as dt_timezone
from unittest import mock
from zoneinfo import ZoneInfo

import pytest
from rest_framework import status

from apps.courses.models import Course
from apps.courses.schedule import (
    MAX_SCHEDULE_DAYS,
    expand_courses_schedule,
    resolve_local_dose_time,
    today_in_timezone,
)

SCHEDULE_URL = '/api/courses/schedule/'


def _course(user, **overrides):
    defaults = {
        'user': user,
        'medicine_name': 'Amoxicillin',
        'dose_amount': '1 capsule',
        'times_of_day': ['08:00'],
        'start_date': date(2026, 1, 1),
        'end_date': None,
        'notes': '',
    }
    defaults.update(overrides)
    return Course.objects.create(**defaults)


class TestDstResolution:
    def test_europe_london_autumn_fallback_keeps_local_hour_and_shifts_utc(
        self, auth_client, user
    ):
        # UK clocks go back on Sunday 25 Oct 2026 at 02:00 BST -> 01:00 GMT.
        _course(
            user,
            times_of_day=['08:00'],
            start_date=date(2026, 10, 24),
            end_date=date(2026, 10, 26),
        )

        response = auth_client.get(
            SCHEDULE_URL,
            {'start': '2026-10-24', 'end': '2026-10-26'},
        )

        assert response.status_code == status.HTTP_200_OK
        assert response['Cache-Control'] == 'no-store'
        assert response.data['timezone'] == 'Europe/London'
        doses = response.data['doses']
        assert len(doses) == 3
        assert [d['local_date'] for d in doses] == ['2026-10-24', '2026-10-25', '2026-10-26']
        assert [d['local_time'] for d in doses] == ['08:00', '08:00', '08:00']
        assert [d['scheduled_time'] for d in doses] == ['08:00', '08:00', '08:00']
        assert [d['dst_adjustment'] for d in doses] == ['none', 'none', 'none']
        assert [d['scheduled_at_utc'] for d in doses] == [
            '2026-10-24T07:00:00Z',
            '2026-10-25T08:00:00Z',
            '2026-10-26T08:00:00Z',
        ]
        t0 = datetime.fromisoformat(doses[0]['scheduled_at_utc'].replace('Z', '+00:00'))
        t1 = datetime.fromisoformat(doses[1]['scheduled_at_utc'].replace('Z', '+00:00'))
        assert (t1 - t0).total_seconds() == 25 * 3600

    def test_europe_london_spring_forward_keeps_local_hour_and_shifts_utc(
        self, auth_client, user
    ):
        # UK clocks jump forward on Sunday 29 Mar 2026 at 01:00 GMT -> 02:00 BST.
        _course(
            user,
            times_of_day=['08:00'],
            start_date=date(2026, 3, 28),
            end_date=date(2026, 3, 30),
        )

        response = auth_client.get(
            SCHEDULE_URL,
            {'start': '2026-03-28', 'end': '2026-03-30'},
        )

        assert response.status_code == status.HTTP_200_OK
        doses = response.data['doses']
        assert len(doses) == 3
        assert [d['local_time'] for d in doses] == ['08:00', '08:00', '08:00']
        assert [d['dst_adjustment'] for d in doses] == ['none', 'none', 'none']
        assert [d['scheduled_at_utc'] for d in doses] == [
            '2026-03-28T08:00:00Z',
            '2026-03-29T07:00:00Z',
            '2026-03-30T07:00:00Z',
        ]
        t0 = datetime.fromisoformat(doses[0]['scheduled_at_utc'].replace('Z', '+00:00'))
        t1 = datetime.fromisoformat(doses[1]['scheduled_at_utc'].replace('Z', '+00:00'))
        assert (t1 - t0).total_seconds() == 23 * 3600

    def test_america_new_york_spring_forward_nonexistent_time_shifts_forward(self):
        # US clocks jump forward on Sunday 8 Mar 2026 at 02:00 EST -> 03:00 EDT.
        local_time, utc_dt, adjustment = resolve_local_dose_time(
            date(2026, 3, 8),
            '02:30',
            ZoneInfo('America/New_York'),
        )

        assert adjustment == 'shifted_forward'
        assert local_time == '03:00'
        assert utc_dt == datetime(2026, 3, 8, 7, 0, tzinfo=dt_timezone.utc)

    def test_america_new_york_fall_back_ambiguous_time_scheduled_once(self, api_client, other_user):
        # other_user lives in America/New_York. Clocks fall back on 1 Nov 2026 at 02:00 EDT -> 01:00 EST.
        _course(
            other_user,
            times_of_day=['01:30'],
            start_date=date(2026, 11, 1),
            end_date=date(2026, 11, 1),
        )
        api_client.force_authenticate(user=other_user)

        response = api_client.get(
            SCHEDULE_URL,
            {'start': '2026-11-01', 'end': '2026-11-01'},
        )

        assert response.status_code == status.HTTP_200_OK
        doses = response.data['doses']
        assert len(doses) == 1
        assert doses[0]['scheduled_time'] == '01:30'
        assert doses[0]['local_time'] == '01:30'
        assert doses[0]['dst_adjustment'] == 'ambiguous_first_occurrence'
        assert doses[0]['scheduled_at_utc'] == '2026-11-01T05:30:00Z'

    def test_australia_lord_howe_thirty_minute_spring_gap_shifts_to_valid_time(self):
        # Lord Howe Island jumps forward 30 minutes on Sunday 4 Oct 2026 at 02:00 -> 02:30.
        local_time, utc_dt, adjustment = resolve_local_dose_time(
            date(2026, 10, 4),
            '02:15',
            ZoneInfo('Australia/Lord_Howe'),
        )

        assert adjustment == 'shifted_forward'
        assert local_time == '02:30'
        assert utc_dt == datetime(2026, 10, 3, 15, 30, tzinfo=dt_timezone.utc)

    def test_africa_lagos_keeps_constant_utc_offset_year_round(self):
        _, march_utc, march_adj = resolve_local_dose_time(
            date(2026, 3, 29),
            '08:00',
            ZoneInfo('Africa/Lagos'),
        )
        _, oct_utc, oct_adj = resolve_local_dose_time(
            date(2026, 10, 25),
            '08:00',
            ZoneInfo('Africa/Lagos'),
        )

        assert march_adj == 'none'
        assert oct_adj == 'none'
        assert march_utc.hour == 7
        assert oct_utc.hour == 7


class TestScheduleApiAndIsolation:
    def test_default_start_uses_user_timezone_not_server_utc_date(self, api_client, user):
        user.timezone = 'Pacific/Auckland'
        user.save(update_fields=['timezone'])
        api_client.force_authenticate(user=user)
        fixed_now = datetime(2026, 11, 20, 23, 30, tzinfo=dt_timezone.utc)

        with mock.patch('apps.courses.schedule.django_timezone.now', return_value=fixed_now):
            assert today_in_timezone('Pacific/Auckland') == date(2026, 11, 21)
            response = api_client.get(SCHEDULE_URL)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['timezone'] == 'Pacific/Auckland'
        assert response.data['start_date'] == '2026-11-21'
        assert response.data['end_date'] == '2026-11-27'

    def test_orders_multiple_courses_chronologically_and_omits_out_of_window(
        self, auth_client, user
    ):
        _course(
            user,
            medicine_name='EveningMed',
            times_of_day=['20:00'],
            start_date=date(2026, 11, 20),
            end_date=None,
        )
        _course(
            user,
            medicine_name='MorningMed',
            times_of_day=['08:00'],
            start_date=date(2026, 11, 20),
            end_date=date(2026, 11, 20),
        )
        _course(
            user,
            medicine_name='FinishedMed',
            times_of_day=['12:00'],
            start_date=date(2026, 11, 1),
            end_date=date(2026, 11, 10),
        )

        response = auth_client.get(
            SCHEDULE_URL,
            {'start': '2026-11-20', 'end': '2026-11-21'},
        )

        assert response.status_code == status.HTTP_200_OK
        assert [
            (d['local_date'], d['local_time'], d['medicine_name'])
            for d in response.data['doses']
        ] == [
            ('2026-11-20', '08:00', 'MorningMed'),
            ('2026-11-20', '20:00', 'EveningMed'),
            ('2026-11-21', '20:00', 'EveningMed'),
        ]

    def test_single_course_schedule_defaults_to_course_range(self, auth_client, user):
        course = _course(
            user,
            medicine_name='Amoxicillin',
            times_of_day=['08:00', '20:00'],
            start_date=date(2026, 10, 24),
            end_date=date(2026, 10, 26),
        )

        response = auth_client.get(f'/api/courses/{course.id}/schedule/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['start_date'] == '2026-10-24'
        assert response.data['end_date'] == '2026-10-26'
        assert len(response.data['doses']) == 6

    def test_excludes_other_users_courses_and_returns_404_on_detail(
        self, auth_client, user, other_user
    ):
        other_course = _course(
            other_user,
            medicine_name='PrivateMed',
            start_date=date(2026, 11, 20),
            end_date=date(2026, 11, 20),
        )

        list_response = auth_client.get(
            SCHEDULE_URL,
            {'start': '2026-11-20', 'end': '2026-11-20'},
        )
        detail_response = auth_client.get(f'/api/courses/{other_course.id}/schedule/')

        assert list_response.status_code == status.HTTP_200_OK
        assert list_response.data['doses'] == []
        assert detail_response.status_code == status.HTTP_404_NOT_FOUND

    def test_rejects_invalid_date_ranges(self, auth_client, user):
        bad_format = auth_client.get(SCHEDULE_URL, {'start': '20-11-2026'})
        reversed_range = auth_client.get(
            SCHEDULE_URL,
            {'start': '2026-11-20', 'end': '2026-11-19'},
        )
        too_wide = auth_client.get(
            SCHEDULE_URL,
            {'start': '2026-01-01', 'end': '2026-06-01'},
        )

        assert bad_format.status_code == status.HTTP_400_BAD_REQUEST
        assert reversed_range.status_code == status.HTTP_400_BAD_REQUEST
        assert too_wide.status_code == status.HTTP_400_BAD_REQUEST

    def test_expand_courses_schedule_enforces_max_days(self):
        with pytest.raises(ValueError, match=str(MAX_SCHEDULE_DAYS)):
            expand_courses_schedule([], 'UTC', date(2026, 1, 1), date(2026, 5, 1))

    def test_requires_authentication(self, api_client, db):
        assert api_client.get(SCHEDULE_URL).status_code == status.HTTP_401_UNAUTHORIZED
