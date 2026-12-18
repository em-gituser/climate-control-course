---
title: "Module 1: Modern C and C++ for firmware"
description: Types that carry meaning, errors without exceptions, and a clean boundary with C.
---

A controller that compiles can still compare a temperature with a humidity, read past the end of an
array or ignore a failed sensor. This module moves those mistakes from the running chip to the
compiler and the tests, without paying for it in flash.

Plan on about 8 hours. It is free.

## By the end you can

- give a quantity its own type, so that mixing two up does not compile;
- use `constexpr`, concepts and `std::span` where they remove a class of mistake;
- report errors as values with `etl::expected`, with exceptions and RTTI switched off;
- show that your firmware has no heap, and say what happens if something asks for one;
- cross between C and C++ without losing what the types prove;
- recognise undefined behaviour and catch it on your own computer.

## In order

1. [Lesson 1: Types that carry meaning](./lesson-1-types-that-carry-meaning.md), with the mid-module
   exercise.
2. [Lesson 2: Errors, ownership and memory](./lesson-2-errors-ownership-and-memory.md).
3. [Lesson 3: The C boundary and undefined behaviour](./lesson-3-the-c-boundary-and-undefined-behaviour.md),
   with the end of module exercise.

## Before you start

Finish Module 0, and rebuild the dev container: this module adds the Embedded Template Library (ETL),
and the container fetches it when the image is built.

```sh
docker build -f .devcontainer/Dockerfile -t climate-dev .
```
