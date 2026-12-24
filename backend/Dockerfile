FROM maven:3.9.9-eclipse-temurin-21 AS build
WORKDIR /build
COPY pom.xml .
COPY src src
RUN mvn -B -DskipTests package
FROM eclipse-temurin:21-jre
RUN groupadd -r pqmigrate && useradd -r -g pqmigrate pqmigrate
WORKDIR /app
COPY --from=build /build/target/pqmigrate-0.0.1-SNAPSHOT.jar app.jar
USER pqmigrate
ENTRYPOINT ["java","-jar","app.jar"]
