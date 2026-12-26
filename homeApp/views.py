from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import OperationalError, ProgrammingError
from django.shortcuts import render
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import ListView

from PanolApp.permissions import puede_solicitar
from PanolApp.selectors import dashboard, documentos_inicio
from UsuarioApp.models import Profile

User = get_user_model()


class HomeView(LoginRequiredMixin, ListView):
    model = User
    template_name = "pages/index.html"
    context_object_name = "usuarios_recientes"

    ACTIVIDAD_MINUTOS = 10

    @method_decorator(never_cache)
    def get(self, request, *args, **kwargs):
        if request.GET.get("fragmento") != "documentos":
            return super().get(request, *args, **kwargs)
        if not puede_solicitar(request.user):
            raise PermissionDenied
        try:
            context = documentos_inicio(request.user, request.GET)
        except (OperationalError, ProgrammingError):
            context = {"documentos_error": True}
        return render(request, "PanolApp/inicio_documentos.html", context)

    def get_queryset(self):
        return (
            User.objects.filter(
                is_active=True,
                last_login__isnull=False,
            )
            .select_related("profile__position_FK")
            .order_by("-last_login", "-pk")[:5]
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        ahora = timezone.now()
        limite_actividad = ahora - timedelta(
            minutes=self.ACTIVIDAD_MINUTOS,
        )

        active_users = set(
            Profile.objects.filter(
                user_FK__is_active=True,
                last_activity__gte=limite_actividad,
                last_activity__lte=ahora,
            ).values_list("user_FK_id", flat=True)
        )

        context.update(
            active_users=active_users,
            usuarios_con_actividad=len(active_users),
            actividad_minutos=self.ACTIVIDAD_MINUTOS,
            actualizado_en=ahora,
        )

        try:
            context.update(dashboard(self.request.user))
            if context["panol_habilitado"]:
                context.update(documentos_inicio(self.request.user, self.request.GET))
        except (OperationalError, ProgrammingError):
            # El módulo puede no tener su esquema instalado todavía.
            # Informar indisponibilidad sin presentarla como cero real.
            context.update(panol_error=True)
        return context
