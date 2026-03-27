FROM node:20-alpine

WORKDIR /app

# Сначала копируем зависимости для кэширования слоев
COPY package*.json ./
RUN npm install

# Копируем остальной код фронтенда
COPY . .

EXPOSE 5173

# Флаг --host обязателен для Vite внутри Docker
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]