FROM golang:1.22-alpine AS build
WORKDIR /src
COPY . .
RUN go mod tidy && go build -o /executor ./cmd

FROM alpine:3.20
RUN apk add --no-cache terraform aws-cli docker-cli bash git
COPY --from=build /executor /executor
EXPOSE 50051
CMD ["/executor"]
