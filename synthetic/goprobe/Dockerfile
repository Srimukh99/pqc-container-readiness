FROM golang:1.25 AS build
WORKDIR /src
COPY main.go .
RUN go mod init pqcr/goprobe && CGO_ENABLED=0 go build -o /goprobe .
FROM gcr.io/distroless/static-debian12
COPY --from=build /goprobe /goprobe
ENTRYPOINT ["/goprobe"]
