# Agent Note: Sunbird runs behind a workbench adapter

Status: implemented

English | [中文](2026-11-03-sunbird-workbench-adapter.zh.md)

## Problem

Sunbird OS provides Douyin collection, analysis, ideation, review, and publishing, but its non-commercial license, local login state, and Python runtime must not become part of the MIT-licensed Harness process.

## Decision

Harness connects to an independently started Sunbird process through its HTTP tool endpoint. The Host plugin registers namespaced tools and keeps publishing disabled by default. The Client plugin contributes a full-page sidebar workbench that embeds Sunbird's local frontend. Sunbird continues to own authentication, data, automation, and licensing.

## Alternatives considered

**Copy Sunbird into this repository.** This would mix incompatible licensing and couple two release and dependency lifecycles.

**Expose only a link.** A link would not let the model use Sunbird's operations and would leave the content workflow outside the Harness workspace.

## Consequences

Both services must be running. Sunbird authentication remains visible inside its embedded page, and model tools require the bearer token in a private profile patch. Publishing appears only when an operator explicitly enables it and remains subject to the ordinary tool permission policy.
