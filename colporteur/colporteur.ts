#!/usr/bin/env node
/**
 * Colporteur - News event publisher
 *
 * This script publishes news.created events to RabbitMQ.
 */

import amqp from 'amqplib';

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
 * Publish news items to RabbitMQ queue
 */
async function publishNews(amqpUrl: string, queueName: string, newsItems: NewsItem[]): Promise<void> {
  console.log(`Connecting to RabbitMQ at ${amqpUrl}...`);

  const connection = await amqp.connect(amqpUrl);
  const channel = await connection.createChannel();

  await channel.assertQueue(queueName, { durable: true });
  console.log(`Publishing to queue: ${queueName}`);

  for (const news of newsItems) {
    const payload = Buffer.from(JSON.stringify(news));
    const sent = channel.sendToQueue(queueName, payload, {
      persistent: true,
      contentType: 'application/json',
    });

    if (sent) {
      console.log(`✓ Published: ${news.name}`);
    } else {
      console.log(`⚠ Buffered by broker client (backpressure): ${news.name}`);
    }
  }

  await channel.close();
  await connection.close();
}

/**
 * Main function
 */
async function main(): Promise<void> {
  // Get broker settings from environment
  const amqpUrl = process.env.RABBITMQ_URL || 'amqp://guest:guest@localhost:5672';
  const queueName = process.env.NEWS_CREATED_QUEUE || 'news.created';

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
    await publishNews(amqpUrl, queueName, newsItems);
    console.log('\n' + '='.repeat(60));
    console.log(`Colporteur completed. Published ${newsItems.length} events.`);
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
