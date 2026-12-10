create table public.usuarios (
  id uuid primary key references auth.users (id) on delete cascade,
  email text,
  nombre text,
  telefono text,
  rol text not null default 'usuario' check (rol in ('usuario', 'admin')),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table public.prestadores (
  id uuid primary key default gen_random_uuid(),
  tipo text not null check (tipo in ('veterinaria', 'laboratorio', 'especialista', 'petshop', 'paseador', 'guarderia', 'peluqueria', 'adiestrador', 'refugio', 'otro')),
  nombre text not null,
  descripcion text,
  telefono text,
  email text,
  direccion text,
  localidad text,
  provincia text,
  ubicacion extensions.geography(Point, 4326),
  horario jsonb not null default '{}'::jsonb,
  logo_url text,
  estado text not null default 'pendiente' check (estado in ('pendiente', 'aprobado', 'rechazado', 'suspendido')),
  creado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table public.prestador_miembros (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  rol text not null check (rol in ('titular', 'profesional', 'recepcion')),
  matricula text,
  activo boolean not null default true,
  creado_en timestamptz not null default now(),
  unique (prestador_id, usuario_id)
);

create table public.servicios (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  nombre text not null,
  descripcion text,
  categoria text,
  duracion_min integer not null default 30 check (duracion_min > 0),
  precio numeric(12, 2) check (precio >= 0),
  activo boolean not null default true,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table public.mascotas (
  id uuid primary key default gen_random_uuid(),
  nombre text not null,
  especie text not null check (especie in ('perro', 'gato', 'ave', 'conejo', 'roedor', 'reptil', 'otro')),
  raza text,
  sexo text not null default 'desconocido' check (sexo in ('macho', 'hembra', 'desconocido')),
  fecha_nacimiento date,
  nacimiento_aproximado boolean not null default false,
  castrada boolean,
  microchip text,
  color text,
  senas text,
  foto_url text,
  fallecida_en date,
  creado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create unique index mascotas_microchip_unico on public.mascotas (microchip) where microchip is not null;

create table public.mascota_tutores (
  id uuid primary key default gen_random_uuid(),
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  usuario_id uuid references public.usuarios (id) on delete cascade,
  nombre_contacto text,
  email_contacto text,
  telefono_contacto text,
  rol text not null default 'titular' check (rol in ('titular', 'familiar', 'cuidador')),
  estado text not null default 'activo' check (estado in ('invitado', 'activo', 'revocado')),
  token_invitacion text unique,
  invitado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check (usuario_id is not null or email_contacto is not null or telefono_contacto is not null),
  unique (mascota_id, usuario_id)
);

create unique index mascota_un_titular on public.mascota_tutores (mascota_id) where rol = 'titular' and estado <> 'revocado';

create table public.pacientes (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  numero_historia text,
  notas text,
  activo boolean not null default true,
  alta_en date not null default current_date,
  creado_en timestamptz not null default now(),
  unique (prestador_id, mascota_id)
);

create table public.turnos (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  servicio_id uuid references public.servicios (id) on delete set null,
  profesional_id uuid references public.usuarios (id) on delete set null,
  inicio timestamptz not null,
  fin timestamptz not null,
  estado text not null default 'pedido' check (estado in ('pedido', 'confirmado', 'atendido', 'ausente', 'cancelado')),
  origen text not null default 'clinica' check (origen in ('clinica', 'tutor')),
  motivo text,
  notas text,
  creado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check (fin > inicio)
);

create table public.atenciones (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete restrict,
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  turno_id uuid unique references public.turnos (id) on delete set null,
  profesional_id uuid references public.usuarios (id) on delete set null,
  fecha timestamptz not null default now(),
  tipo text not null default 'consulta' check (tipo in ('consulta', 'control', 'vacunacion', 'estudio', 'cirugia', 'urgencia', 'otro')),
  motivo text,
  anamnesis text,
  examen text,
  diagnostico text,
  tratamiento text,
  indicaciones text,
  proximo_control date,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table public.condiciones (
  id uuid primary key default gen_random_uuid(),
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  tipo text not null check (tipo in ('alergia', 'cronica', 'otra')),
  descripcion text not null,
  desde date,
  activa boolean not null default true,
  prestador_id uuid references public.prestadores (id) on delete set null,
  registrada_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now()
);

create table public.recetas (
  id uuid primary key default gen_random_uuid(),
  atencion_id uuid not null references public.atenciones (id) on delete cascade,
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  medicamento text not null,
  presentacion text,
  dosis text,
  frecuencia text,
  via text,
  duracion_dias integer check (duracion_dias > 0),
  indicaciones text,
  creado_en timestamptz not null default now()
);

create table public.preventivos (
  id uuid primary key default gen_random_uuid(),
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  prestador_id uuid references public.prestadores (id) on delete set null,
  atencion_id uuid references public.atenciones (id) on delete set null,
  tipo text not null check (tipo in ('vacuna', 'desparasitacion_interna', 'desparasitacion_externa', 'otro')),
  producto text not null,
  lote text,
  aplicada_en date not null,
  proxima_en date,
  aplicada_por uuid references public.usuarios (id) on delete set null,
  notas text,
  creado_en timestamptz not null default now(),
  check (proxima_en is null or proxima_en >= aplicada_en)
);

create table public.mediciones (
  id uuid primary key default gen_random_uuid(),
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  atencion_id uuid references public.atenciones (id) on delete set null,
  tipo text not null check (tipo in ('peso', 'altura', 'largo', 'cintura', 'temperatura', 'condicion_corporal', 'nota')),
  valor numeric(10, 3),
  unidad text,
  nota text,
  foto_url text,
  medido_en timestamptz not null default now(),
  registrado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  check (tipo = 'nota' or valor is not null)
);

create table public.adjuntos (
  id uuid primary key default gen_random_uuid(),
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  atencion_id uuid references public.atenciones (id) on delete set null,
  tipo text not null check (tipo in ('estudio', 'resultado', 'foto', 'receta', 'factura', 'otro')),
  nombre text not null,
  ruta_storage text not null unique,
  mime text,
  bytes bigint check (bytes >= 0),
  subido_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now()
);

create table public.notificaciones (
  id uuid primary key default gen_random_uuid(),
  usuario_id uuid references public.usuarios (id) on delete cascade,
  email text,
  canal text not null default 'email' check (canal in ('email', 'push')),
  tipo text not null,
  asunto text,
  cuerpo text,
  datos jsonb not null default '{}'::jsonb,
  programada_para timestamptz not null default now(),
  estado text not null default 'pendiente' check (estado in ('pendiente', 'enviada', 'error', 'cancelada')),
  intentos integer not null default 0,
  error text,
  enviada_en timestamptz,
  creado_en timestamptz not null default now(),
  check (usuario_id is not null or email is not null)
);
