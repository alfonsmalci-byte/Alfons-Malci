#pragma once

#include <atomic>
#include <string>

constexpr int LUNA_CONTEXT_TOKENS = 1024;
constexpr int LUNA_OUTPUT_TOKENS = 160;
std::string luna_generate(const std::string & path, const std::string & user_text,
                          int threads, std::atomic_bool & cancelled);
