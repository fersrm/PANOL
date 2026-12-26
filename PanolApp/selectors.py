from datetime import timedelta

from django.db.models import Count, F, Q, Sum, Value
from django.db.models.functions import Concat, TruncDate
from django.utils import timezone

from .models import Articulo, Devolucion, Prestamo, Solicitud
from .permissions import puede_operar, puede_solicitar


def solicitudes_visibles(user):
    qs = Solicitud.objects.select_related(
        "propietario", "carrera", "asignatura", "resuelta_por"
    )
    return qs if puede_operar(user) else qs.filter(propietario=user)


def prestamos_visibles(user):
    qs = Prestamo.objects.select_related(
        "beneficiario", "operador", "solicitud"
    ).prefetch_related("lineas")
    return qs if puede_operar(user) else qs.filter(beneficiario=user)


def estados_documentos(prestamos):
    if prestamos:
        return [("abierto", "Abiertos"), ("cerrado", "Cerrados"), ("vencido", "Vencidos")]
    return list(Solicitud.Estado.choices)


def filtrar_documentos(qs, prestamos, data):
    campo_fecha = "entregado__date" if prestamos else "creada__date"
    for campo, sufijo in (("desde", "gte"), ("hasta", "lte")):
        if data.get(campo):
            qs = qs.filter(**{f"{campo_fecha}__{sufijo}": data[campo]})
    if data.get("estado"):
        if prestamos:
            qs = qs.filter(cerrado=data["estado"] == "cerrado")
            if data["estado"] == "vencido":
                qs = qs.filter(fecha_limite__lt=timezone.localdate())
        else:
            qs = qs.filter(estado=data["estado"])
    if data.get("q"):
        q = data["q"]
        persona = "beneficiario" if prestamos else "propietario"
        qs = qs.alias(
            nombre_persona=Concat(
                f"{persona}__first_name", Value(" "), f"{persona}__last_name"
            )
        )
        cond = (
            Q(**{f"{persona}__username__icontains": q})
            | Q(nombre_persona__icontains=q)
            | Q(lineas__nombre__icontains=q)
        )
        if prestamos:
            numero = q.upper().removeprefix("PRE-")
            if numero.isascii() and numero.isdecimal() and len(numero) < 18:
                cond |= Q(pk=int(numero))
        else:
            cond |= Q(folio__icontains=q.upper().removeprefix("SOL-"))
            numero = q.upper().removeprefix("SOL-")
            if numero.isascii() and numero.isdecimal() and len(numero) < 18:
                cond |= Q(pk=int(numero))
        qs = qs.filter(cond).distinct()
    return qs


def documentos_inicio(user, params):
    prestamos = params.get("tipo") == "prestamos"
    estados = estados_documentos(prestamos)
    estado = params.get("estado", "")
    if estado not in dict(estados):
        estado = ""
    buscar = params.get("q", "").strip()[:200]
    qs = prestamos_visibles(user) if prestamos else solicitudes_visibles(user)
    qs = filtrar_documentos(qs, prestamos, {"estado": estado, "q": buscar})
    if not prestamos:
        qs = qs.prefetch_related("lineas")
    return {
        "documentos_prestamos": prestamos,
        "documentos_tipo": "prestamos" if prestamos else "solicitudes",
        "documentos_estado": estado,
        "documentos_estados": estados,
        "documentos_buscar": buscar,
        "documentos_total": qs.count(),
        "documentos_filas": list(qs[:5]),
    }


def dashboard(user):
    if not puede_solicitar(user):
        return {"panol_habilitado": False}
    globales = puede_operar(user)
    hoy = timezone.localdate()
    inicio = hoy - timedelta(days=29)
    solicitudes = solicitudes_visibles(user)
    prestamos = prestamos_visibles(user)
    recepciones = Devolucion.objects.filter(
        Q(lineas__utilizables__gt=0) | Q(lineas__danados__gt=0)
    )
    if not globales:
        recepciones = recepciones.filter(prestamo__beneficiario=user)
    tarjetas = [
        {
            "etiqueta": "Préstamos abiertos",
            "tipo": "prestamos",
            "estado": "abierto",
            "estilo": "info",
            "valor": prestamos.filter(cerrado=False).count(),
        },
        {
            "etiqueta": "Préstamos vencidos",
            "tipo": "prestamos",
            "estado": "vencido",
            "estilo": "danger",
            "valor": prestamos.filter(cerrado=False, fecha_limite__lt=hoy).count(),
        },
        {
            "etiqueta": "Solicitudes pendientes",
            "tipo": "solicitudes",
            "estado": "pendiente",
            "estilo": "warning",
            "valor": solicitudes.filter(estado="pendiente").count(),
        },
        {
            "etiqueta": "Aprobadas por entregar",
            "tipo": "solicitudes",
            "estado": "aprobada",
            "estilo": "success",
            "valor": solicitudes.filter(estado="aprobada").count(),
        },
    ]
    indicadores = [tarjetas[i] for i in (2, 3, 0, 1)]
    if globales:
        articulos = Articulo.objects.filter(activo=True, categoria__activo=True)
        tarjetas += [
            {"etiqueta": "Artículos activos", "valor": articulos.count()},
            {
                "etiqueta": "Unidades disponibles",
                "valor": articulos.aggregate(n=Sum("disponible"))["n"] or 0,
            },
            {
                "etiqueta": "Artículos bajo mínimo",
                "valor": articulos.filter(disponible__lt=F("minimo")).count(),
            },
        ]
    entregas = {
        row["dia"]: row["n"]
        for row in prestamos.filter(entregado__date__range=(inicio, hoy))
        .order_by()
        .annotate(dia=TruncDate("entregado"))
        .values("dia")
        .annotate(n=Count("pk"))
    }
    devueltos = {
        row["dia"]: row["n"]
        for row in recepciones.filter(fecha__date__range=(inicio, hoy))
        .order_by()
        .annotate(dia=TruncDate("fecha"))
        .values("dia")
        .annotate(n=Count("pk", distinct=True))
    }
    dias = [inicio + timedelta(days=i) for i in range(30)]
    return {
        "panol_habilitado": True,
        "panol_global": globales,
        "panol_tarjetas": tarjetas,
        "panol_indicadores": indicadores,
        "panol_inventario": tarjetas[4:],
        "panol_grafico": {
            "dias": [d.strftime("%d/%m") for d in dias],
            "entregas": [entregas.get(d, 0) for d in dias],
            "devoluciones": [devueltos.get(d, 0) for d in dias],
        },
        "panol_total_entregas": sum(entregas.values()),
        "panol_total_recepciones": sum(devueltos.values()),
    }
