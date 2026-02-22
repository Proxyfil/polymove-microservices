FROM node:20-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./
COPY tsconfig.json ./

# Install dependencies
RUN npm install

# Copy proto file
COPY proto /app/proto

# Copy TypeScript source
COPY colporteur.ts ./

# Build TypeScript
RUN npm run build

# Run the script
CMD ["npm", "start"]
