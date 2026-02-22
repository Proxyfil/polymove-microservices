#!/usr/bin/env node
/**
 * Colporteur - News feeding script for MI8 service
 * 
 * This script connects to MI8 via gRPC and sends news items.
 */

import * as grpc from '@grpc/grpc-js';
import * as protoLoader from '@grpc/proto-loader';
import * as path from 'path';

// Load proto file - adjust path based on whether running from dist or root
const PROTO_PATH = path.join(__dirname, '..', 'proto', 'news.proto');

const packageDefinition = protoLoader.loadSync(PROTO_PATH, {
  keepCase: true,
  longs: String,
  enums: String,
  defaults: true,
  oneofs: true,
});

const newsProto = grpc.loadPackageDefinition(packageDefinition).news as any;

interface NewsItem {
  name: string;
  source: string;
  date: string;
  tags: string[];
  city: string;
  country: string;
}

/**
 * Create a news item with current timestamp
 */
function createNewsItem(
  name: string,
  source: string,
  tags: string[],
  city: string,
  country: string
): NewsItem {
  return {
    name,
    source,
    date: new Date().toISOString(),
    tags,
    city,
    country,
  };
}

/**
 * Send news items to MI8 service
 */
async function sendNews(mi8Host: string, newsItems: NewsItem[]): Promise<void> {
  console.log(`Connecting to MI8 at ${mi8Host}...`);

  const client = new newsProto.NewsService(
    mi8Host,
    grpc.credentials.createInsecure()
  );

  const sendPromises = newsItems.map((news) => {
    return new Promise<void>((resolve, reject) => {
      client.CreateNews({ news }, (error: any, response: any) => {
        if (error) {
          console.log(`✗ gRPC Error sending ${news.name}: ${error.message}`);
          resolve(); // Don't reject, continue with other items
        } else if (response.success) {
          console.log(`✓ Successfully sent: ${news.name}`);
          resolve();
        } else {
          console.log(`✗ Failed to send ${news.name}: ${response.message}`);
          resolve();
        }
      });
    });
  });

  await Promise.all(sendPromises);
  
  // Close the client
  client.close();
}

/**
 * Main function
 */
async function main(): Promise<void> {
  // Get MI8 host from environment or use default
  const mi8Host = process.env.MI8_HOST || 'localhost:50051';

  console.log('='.repeat(60));
  console.log('Colporteur - News Feed Script');
  console.log('='.repeat(60));

  // Sample news items to send
  const newsItems: NewsItem[] = [
    createNewsItem(
      'Barcelona Hosts International AI Summit',
      'El País',
      ['AI', 'technology', 'conference', 'innovation'],
      'Barcelona',
      'Spain'
    ),
    createNewsItem(
      'Amsterdam Green Transportation Initiative',
      'NL Times',
      ['environment', 'transportation', 'sustainability'],
      'Amsterdam',
      'Netherlands'
    ),
    createNewsItem(
      'Tokyo Olympic Legacy Project Completed',
      'Japan Today',
      ['sports', 'infrastructure', 'Olympics'],
      'Tokyo',
      'Japan'
    ),
    createNewsItem(
      'New York Affordable Housing Program Launched',
      'New York Times',
      ['housing', 'policy', 'social'],
      'New York',
      'United States'
    ),
    createNewsItem(
      'Singapore Quantum Computing Research Breakthrough',
      'Straits Times',
      ['science', 'quantum', 'research', 'technology'],
      'Singapore',
      'Singapore'
    ),
  ];

  console.log(`\nPreparing to send ${newsItems.length} news items...`);
  
  try {
    await sendNews(mi8Host, newsItems);
    console.log('\n' + '='.repeat(60));
    console.log(`Colporteur completed. Sent ${newsItems.length} news items.`);
    console.log('='.repeat(60));
  } catch (error) {
    console.error('Error:', error);
    process.exit(1);
  }
}

// Run if this is the main module
if (require.main === module) {
  main().catch((error) => {
    console.error('Fatal error:', error);
    process.exit(1);
  });
}
