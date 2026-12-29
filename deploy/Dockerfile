# The PromptWorld image: CAVE's neutral base (Claude Code, node, python), the current CAVE, SDNA and cave-teams over it, the
# plugins the agents load, and the application with its page built. `build.sh build` stages the context; a source it could
# not reach is an empty folder there, and that part is left out.
#
# It holds no key, no login and no author's tome: those come when a container is made of it (`build.sh boot`).
ARG BASE=ghcr.io/sancovp/cave-harness-base:v1.0.0
FROM ${BASE}
USER root

# The import name `uco` is the distribution `universal-chain-ontology`; the name `uco` on PyPI is another's.
RUN pip install --no-cache-dir --no-deps 'universal-chain-ontology>=0.1.0'
# `mcp` is pinned with the SDK: a newer one raises pydantic past what CAVE's base holds.
RUN pip install --no-cache-dir 'mcp==1.12.4' 'claude-agent-sdk==0.1.19' 'croniter==2.0.7' uv
COPY packages/ /tmp/packages/
# Each package of ours is installed from its source, without its dependencies, which the base has. The wheels stay in
# /opt/wheels, where `uv run --with` finds a version that no index carries.
RUN mkdir -p /opt/wheels \
 && for p in /tmp/packages/*/; do [ -f "$p/pyproject.toml" ] && pip wheel --no-cache-dir --no-deps -w /opt/wheels "$p"; done; \
    pip install --no-cache-dir --no-deps /opt/wheels/*.whl && rm -rf /tmp/packages

COPY app/ /app/promptworld/
WORKDIR /app/promptworld/frontend
RUN npm ci && npm run build && rm -rf node_modules
WORKDIR /app/promptworld

COPY plugins/ /opt/plugins/
COPY app/deploy/promptworld.json /app/promptworld/promptworld.json
COPY app/deploy/claude-settings.json /home/ceo/.claude/settings.json
COPY app/deploy/entrypoint.sh /opt/entrypoint.sh
RUN chmod +x /opt/entrypoint.sh && mkdir -p /instance && chown -R ceo:ceo /opt/plugins /app /instance /home/ceo/.claude

ENV PROMPTWORLD_DIR=/instance PROMPTWORLD_HOST=0.0.0.0 PORT=3858 UV_FIND_LINKS=/opt/wheels \
    HOME=/home/ceo PATH=/home/ceo/.local/bin:/usr/local/bin:/usr/bin:/bin
VOLUME ["/instance", "/home/ceo/.claude"]
EXPOSE 3858
ENTRYPOINT ["/opt/entrypoint.sh"]
