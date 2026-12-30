{{- define "opspilot.name" -}}
{{- printf "%s-opspilot" .Release.Name | trunc 56 | trimSuffix "-" -}}
{{- end -}}
{{- define "opspilot.labels" -}}
app.kubernetes.io/name: opspilot
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}
