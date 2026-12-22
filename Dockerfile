# Dedicated server: docker build -t tusk-and-tide-server . && docker run -p 7777:7777 -v tt-data:/data tusk-and-tide-server
FROM rust:1-slim-bookworm AS build
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY crates ./crates
RUN --mount=type=cache,target=/usr/local/cargo/registry --mount=type=cache,target=/src/target \
    cargo build --release --locked -p tt-server && cp target/release/tt-server /tt-server

FROM debian:bookworm-slim
RUN useradd --uid 10001 --user-group --no-create-home tusk && install -d -o tusk /data
COPY --from=build /tt-server /usr/local/bin/tt-server
COPY deploy/entrypoint.sh /usr/local/bin/entrypoint.sh
ENV TT_DATA_DIR=/data PORT=7777
VOLUME /data
EXPOSE 7777
ENTRYPOINT ["entrypoint.sh"]
