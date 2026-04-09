FROM nginx:alpine

RUN printf "ok\n" > /usr/share/nginx/html/health \
	&& sed -i 's/listen       80;/listen       5000;/' /etc/nginx/conf.d/default.conf

EXPOSE 5000

CMD ["nginx", "-g", "daemon off;"]
