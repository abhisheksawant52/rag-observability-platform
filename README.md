# 📊 RAG Observability Platform

![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-Enabled-blue)
![Prometheus](https://img.shields.io/badge/Prometheus-Metrics-orange)
![Grafana](https://img.shields.io/badge/Grafana-Dashboards-yellow)

## Overview
Enterprise observability platform for RAG applications.

## Features
- Prompt tracing
- Retrieval metrics
- Latency monitoring
- Hallucination tracking
- Grafana dashboards
- Prometheus metrics
- OpenTelemetry integration

## Architecture

User -> RAG API -> OpenTelemetry
                  -> Prometheus
                  -> Grafana
                  -> Evaluation Engine
