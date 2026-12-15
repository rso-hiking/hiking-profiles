{{/*
Reusable template snippets. Files starting with "_" produce no Kubernetes object;
other templates use these with: include "profiles.labels" .
Label names follow the Kubernetes convention (app.kubernetes.io/...), so kubectl, k9s and
later Grafana understand them.
*/}}

{{/*
Labels that identify this release's objects. Deployment and Service selectors use them
(together with app.kubernetes.io/component) to find the right pods.
Never change them after the first install: a Deployment's selector cannot be changed.
*/}}
{{- define "profiles.selectorLabels" -}}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
All labels we put on every object: the selector labels plus some information.
*/}}
{{- define "profiles.labels" -}}
{{ include "profiles.selectorLabels" . }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Name of the Secret that holds DATABASE_URL (see "Where the service gets its database" in
values.yaml): the chart's own Secret when it runs PostgreSQL, otherwise database.existingSecret.
Empty = no database (in-memory mode).
*/}}
{{- define "profiles.dbSecretName" -}}
{{- if .Values.postgresql.enabled -}}
{{ .Release.Name }}-db
{{- else -}}
{{ .Values.database.existingSecret }}
{{- end -}}
{{- end }}

{{/*
The DATABASE_URL environment variable, read from that Secret. Used by the app container and by
the migrate and seed initContainers, so all three always use the same database.
*/}}
{{- define "profiles.databaseEnv" -}}
- name: DATABASE_URL
  valueFrom:
    secretKeyRef:
      name: {{ include "profiles.dbSecretName" . }}
      key: DATABASE_URL
{{- end }}
