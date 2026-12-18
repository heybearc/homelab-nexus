FROM node:22-alpine
WORKDIR /app
COPY package.json server.js ./
RUN npm install --omit=dev
COPY server.js ./
USER node
EXPOSE 2525
CMD ["node", "server.js"]
