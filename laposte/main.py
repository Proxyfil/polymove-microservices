import asyncio
import json
import os
from typing import Dict, Literal, Optional

import aio_pika
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


class Subscriber(BaseModel):
    studentId: int
    domain: str
    channel: Literal["discord", "email"] = "email"
    contact: str = ""
    enabled: bool = True


class UpdateSubscriberDto(BaseModel):
    domain: Optional[str] = None
    channel: Optional[Literal["discord", "email"]] = None
    contact: Optional[str] = None
    enabled: Optional[bool] = None


app = FastAPI(title="La Poste API", version="1.0.0")

subscribers: Dict[int, Subscriber] = {}
subscribers_lock = asyncio.Lock()
consumer_task: Optional[asyncio.Task] = None
offer_consumer_task: Optional[asyncio.Task] = None


async def consume_student_registered_events() -> None:
    rabbitmq_url = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672")
    queue_name = os.getenv("STUDENT_REGISTERED_QUEUE", "student.registered")

    while True:
        try:
            connection = await aio_pika.connect_robust(rabbitmq_url)
            channel = await connection.channel()
            await channel.set_qos(prefetch_count=20)

            queue = await channel.declare_queue(queue_name, durable=True)

            print(f"La Poste consumer subscribed to queue '{queue_name}' at {rabbitmq_url}")

            async with queue.iterator() as queue_iter:
                async for message in queue_iter:
                    async with message.process(requeue=False):
                        try:
                            payload = json.loads(message.body.decode("utf-8"))

                            student_id = payload.get("studentId") or payload.get("StudentId")
                            name = payload.get("name") or payload.get("Name") or ""
                            domain = payload.get("domain") or payload.get("Domain")

                            if student_id is None or domain is None:
                                raise ValueError("Missing required student.registered fields")

                            async with subscribers_lock:
                                existing = subscribers.get(int(student_id))
                                if existing:
                                    existing.domain = domain
                                else:
                                    subscribers[int(student_id)] = Subscriber(
                                        studentId=int(student_id),
                                        domain=domain,
                                        channel="email",
                                        contact=name,
                                        enabled=True,
                                    )
                        except Exception as err:
                            print(f"Invalid student.registered event ignored: {err}")
        except Exception as err:
            print(f"La Poste student.registered consumer error: {err}. Retrying in 3 seconds...")
            await asyncio.sleep(3)


async def consume_offer_created_events() -> None:
    rabbitmq_url = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672")
    queue_name = os.getenv("OFFER_CREATED_QUEUE", "offer.created.laposte")
    exchange_name = os.getenv("OFFER_CREATED_EXCHANGE", "offer.created")

    while True:
        try:
            connection = await aio_pika.connect_robust(rabbitmq_url)
            channel = await connection.channel()
            await channel.set_qos(prefetch_count=20)
            exchange = await channel.declare_exchange(
                exchange_name,
                aio_pika.ExchangeType.FANOUT,
                durable=True,
            )

            queue = await channel.declare_queue(queue_name, durable=True)
            await queue.bind(exchange)

            print(
                f"La Poste consumer subscribed to exchange '{exchange_name}' "
                f"via queue '{queue_name}' at {rabbitmq_url}"
            )

            async with queue.iterator() as queue_iter:
                async for message in queue_iter:
                    async with message.process(requeue=False):
                        try:
                            payload = json.loads(message.body.decode("utf-8"))
                            offer_id = payload.get("offerId")
                            title = payload.get("title", "New offer")
                            city = payload.get("city", "Unknown city")
                            domain = payload.get("domain")

                            if not offer_id or not domain:
                                raise ValueError("Missing required offer.created fields")

                            async with subscribers_lock:
                                matching_subscribers = [
                                    s for s in subscribers.values()
                                    if s.enabled and s.domain.lower() == domain.lower()
                                ]

                            for subscriber in matching_subscribers:
                                target = subscriber.contact or f"student-{subscriber.studentId}"
                                print(
                                    "Sending "
                                    f"{subscriber.channel} alert to {target}: "
                                    f"New offer '{title}' in {city} (offerId={offer_id})"
                                )
                        except Exception as err:
                            print(f"Invalid offer.created event ignored: {err}")
        except Exception as err:
            print(f"La Poste offer.created consumer error: {err}. Retrying in 3 seconds...")
            await asyncio.sleep(3)


@app.on_event("startup")
async def startup_event():
    global consumer_task
    global offer_consumer_task
    consumer_task = asyncio.create_task(consume_student_registered_events())
    offer_consumer_task = asyncio.create_task(consume_offer_created_events())


@app.on_event("shutdown")
async def shutdown_event():
    global consumer_task
    global offer_consumer_task
    if consumer_task:
        consumer_task.cancel()
        try:
            await consumer_task
        except asyncio.CancelledError:
            pass

    if offer_consumer_task:
        offer_consumer_task.cancel()
        try:
            await offer_consumer_task
        except asyncio.CancelledError:
            pass


@app.get("/health")
def health_check():
    return {"service": "laposte", "status": "healthy"}


@app.get("/subscribers/{student_id}")
async def get_subscriber(student_id: int):
    async with subscribers_lock:
        subscriber = subscribers.get(student_id)
        if not subscriber:
            raise HTTPException(status_code=404, detail="Subscriber not found")
        return subscriber


@app.put("/subscribers/{student_id}")
async def update_subscriber(student_id: int, request: UpdateSubscriberDto):
    async with subscribers_lock:
        subscriber = subscribers.get(student_id)
        if not subscriber:
            raise HTTPException(status_code=404, detail="Subscriber not found")

        if request.domain is not None:
            subscriber.domain = request.domain
        if request.channel is not None:
            subscriber.channel = request.channel
        if request.contact is not None:
            subscriber.contact = request.contact
        if request.enabled is not None:
            subscriber.enabled = request.enabled

        return subscriber


@app.delete("/subscribers/{student_id}")
async def delete_subscriber(student_id: int):
    async with subscribers_lock:
        if student_id not in subscribers:
            raise HTTPException(status_code=404, detail="Subscriber not found")

        del subscribers[student_id]

    return {"message": "Subscriber removed successfully", "studentId": student_id}
