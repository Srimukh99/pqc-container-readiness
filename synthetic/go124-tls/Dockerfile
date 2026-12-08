FROM golang:1.24 AS build
WORKDIR /src
COPY main.go .
RUN go mod init pqcr/go124tls && CGO_ENABLED=0 go build -o /server .

FROM gcr.io/distroless/static-debian12
COPY --from=build /server /server
EXPOSE 443
USER 0
ENTRYPOINT ["/server"]
