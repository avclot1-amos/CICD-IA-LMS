ARG PHP_BASE=php:8.3-apache
ARG COMPOSER_BASE=composer:2.8
FROM ${COMPOSER_BASE} AS vendor
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --prefer-dist --no-interaction --no-scripts --ignore-platform-reqs
FROM ${PHP_BASE}
RUN apt-get update && apt-get install -y --no-install-recommends libonig-dev libcurl4-openssl-dev && docker-php-ext-install pdo_mysql mbstring curl && rm -rf /var/lib/apt/lists/* && a2enmod rewrite headers
COPY docker/apache.conf /etc/apache2/sites-available/000-default.conf
COPY docker/php.ini /usr/local/etc/php/conf.d/security.ini
WORKDIR /var/www/amos
COPY --from=vendor /app/vendor ./vendor
COPY src ./src
COPY public ./public
COPY scripts ./scripts
COPY tests ./tests
RUN chown -R root:root /var/www/amos && chmod -R go-w /var/www/amos
EXPOSE 80
