from datetime import date, timedelta

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Course
from .schedule import MAX_SCHEDULE_DAYS, expand_courses_schedule, today_in_timezone
from .serializers import CourseScheduleResponseSerializer, CourseSerializer


def _parse_date_param(raw_value: str | None, param_name: str, fallback: date) -> date:
    if raw_value is None or raw_value == '':
        return fallback
    try:
        return date.fromisoformat(raw_value)
    except ValueError as exc:
        raise ValidationError(
            {param_name: 'Use YYYY-MM-DD date format.'}
        ) from exc


def _parse_date_range(request, default_start: date, default_end: date) -> tuple[date, date]:
    start_date = _parse_date_param(request.query_params.get('start'), 'start', default_start)
    end_date = _parse_date_param(request.query_params.get('end'), 'end', default_end)
    if end_date < start_date:
        raise ValidationError({'end': 'End date cannot be before start date.'})
    if (end_date - start_date).days + 1 > MAX_SCHEDULE_DAYS:
        raise ValidationError(
            {'end': f'Date range cannot exceed {MAX_SCHEDULE_DAYS} days.'}
        )
    return start_date, end_date


@extend_schema_view(
    list=extend_schema(tags=['courses'], description='List all medicine courses for the signed-in user.'),
    create=extend_schema(tags=['courses'], description='Record a new medicine course.'),
    retrieve=extend_schema(tags=['courses'], description='Retrieve a single medicine course.'),
    partial_update=extend_schema(tags=['courses'], description='Update fields on a medicine course.'),
    update=extend_schema(tags=['courses'], description='Replace a medicine course.'),
    destroy=extend_schema(tags=['courses'], description='Delete a medicine course.'),
)
class CourseViewSet(viewsets.ModelViewSet):
    """CRUD and DST-safe schedule endpoints for the authenticated user's medication courses."""

    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Course.objects.none()
        return Course.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @extend_schema(
        operation_id='courses_schedule_overview',
        tags=['courses'],
        description='List every scheduled dose across all courses on the signed-in user’s local clock.',
        parameters=[
            OpenApiParameter('start', OpenApiTypes.DATE, description='Inclusive start date (YYYY-MM-DD).'),
            OpenApiParameter('end', OpenApiTypes.DATE, description='Inclusive end date (YYYY-MM-DD).'),
        ],
        responses={200: CourseScheduleResponseSerializer},
    )
    @action(detail=False, methods=['get'], url_path='schedule')
    def schedule(self, request):
        default_start = today_in_timezone(request.user.timezone)
        default_end = default_start + timedelta(days=6)
        start_date, end_date = _parse_date_range(request, default_start, default_end)
        doses = expand_courses_schedule(
            self.get_queryset(),
            request.user.timezone,
            start_date,
            end_date,
        )
        serializer = CourseScheduleResponseSerializer(
            {
                'timezone': request.user.timezone,
                'start_date': start_date,
                'end_date': end_date,
                'doses': doses,
            }
        )
        return Response(serializer.data)

    @extend_schema(
        operation_id='courses_schedule_detail',
        tags=['courses'],
        description='List every scheduled dose for one course on the signed-in user’s local clock.',
        parameters=[
            OpenApiParameter('start', OpenApiTypes.DATE, description='Inclusive start date (YYYY-MM-DD).'),
            OpenApiParameter('end', OpenApiTypes.DATE, description='Inclusive end date (YYYY-MM-DD).'),
        ],
        responses={200: CourseScheduleResponseSerializer},
    )
    @action(detail=True, methods=['get'], url_path='schedule')
    def course_schedule(self, request, pk=None):
        course = self.get_object()
        default_start = course.start_date
        default_end = (
            min(course.end_date, default_start + timedelta(days=MAX_SCHEDULE_DAYS - 1))
            if course.end_date is not None
            else default_start + timedelta(days=6)
        )
        start_date, end_date = _parse_date_range(request, default_start, default_end)
        doses = expand_courses_schedule(
            [course],
            request.user.timezone,
            start_date,
            end_date,
        )
        serializer = CourseScheduleResponseSerializer(
            {
                'timezone': request.user.timezone,
                'start_date': start_date,
                'end_date': end_date,
                'doses': doses,
            }
        )
        return Response(serializer.data)
