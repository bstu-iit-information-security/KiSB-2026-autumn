#pragma once

#include "curve.h"

constexpr unsigned candidate_count = 100;
using Candidates = std::array<Bytes32, candidate_count>;

bool first_valid_scalar(const Candidates& candidates, const U256& order, U256& result);
bool random_scalar(const U256& order, U256& result);
Point multiply_secret(const Curve& curve, const U256& scalar, const Point& point);
void wipe(U256& value);
