"""Excecoes de dominio, mapeadas para respostas HTTP pelos handlers em main.py."""

from __future__ import annotations


class DomainError(Exception):
    """Erro base de dominio da aplicacao."""


class NotFoundError(DomainError):
    """O recurso solicitado nao existe."""


class ForbiddenError(DomainError):
    """O usuario autenticado nao tem permissao para executar a acao."""


class ConflictError(DomainError):
    """A operacao conflita com o estado atual do recurso (ex.: transicao de status invalida)."""
